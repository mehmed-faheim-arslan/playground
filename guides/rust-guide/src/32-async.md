# Async Rust

## What to expect from this chapter

Threads (chapter 24) cost memory and scheduling for each one, which is fine for
dozens and painful for tens of thousands. Network servers spend most of their time
**waiting**: for a client to send, for a database to answer, for a timer. Async
Rust lets one thread run thousands of such waiting tasks: an `async fn` returns a
**future**, a value describing work that can pause at each `.await` and resume
later, and a **runtime** (almost always **tokio**) runs futures on a small pool of
threads, switching between them whenever one waits. This chapter covers `async` and
`.await`, why futures are lazy, tokio's tasks, timers, I/O and channels, the `Send`
rules for spawned tasks, and the pitfalls, and says when async is worth its
complexity.

## Futures are lazy

```rust-frag
async fn hello() { println!("hi"); }

fn main() {
    hello();                   // warning: unused implementer of `Future` that must be used
    println!("main done");     // prints only "main done"
}
```

Calling an `async fn` doesn't run its body. It returns a future, and nothing happens
until something **polls** it, which is what `.await` does inside another async
function, and what a runtime does at the top. The standard library defines the
`Future` trait and the `async`/`.await` syntax but no runtime; you choose one as a
dependency.

## The tour, with tokio

```sh
$ cargo add tokio --features full
```

```rust-nocheck
use std::time::{Duration, Instant};
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};
use tokio::net::{TcpListener, TcpStream};
use tokio::time::{sleep, timeout};

async fn fetch(id: u32, ms: u64) -> String {
    sleep(Duration::from_millis(ms)).await;
    format!("job {id} after {ms} ms")
}

async fn serve(listener: TcpListener) -> std::io::Result<()> {
    loop {
        let (stream, _) = listener.accept().await?;
        tokio::spawn(async move {
            let (r, mut w) = stream.into_split();
            let mut lines = BufReader::new(r).lines();
            while let Ok(Some(line)) = lines.next_line().await {
                let reply = format!("{}\n", line.to_uppercase());
                if w.write_all(reply.as_bytes()).await.is_err() {
                    break;
                }
            }
        });
    }
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let start = Instant::now();
    let (a, b) = tokio::join!(fetch(1, 200), fetch(2, 300));
    println!("{a}; {b}; elapsed {} ms", start.elapsed().as_millis() / 100 * 100);

    let start = Instant::now();
    let handles: Vec<_> = (0..10_000).map(|i| tokio::spawn(fetch(i, 100))).collect();
    let mut done = 0;
    for h in handles {
        h.await.unwrap();
        done += 1;
    }
    println!("{done} tasks, elapsed {} ms", start.elapsed().as_millis() / 100 * 100);

    match timeout(Duration::from_millis(50), fetch(9, 500)).await {
        Ok(s) => println!("{s}"),
        Err(_) => println!("timed out"),
    }

    let listener = TcpListener::bind("127.0.0.1:0").await?;
    let addr = listener.local_addr()?;
    tokio::spawn(serve(listener));
    let (r, mut w) = TcpStream::connect(addr).await?.into_split();
    w.write_all(b"async\n").await?;
    let mut reply = String::new();
    BufReader::new(r).read_line(&mut reply).await?;
    print!("echo: {reply}");
    Ok(())
}
```

```
$ cargo run --release
job 1 after 200 ms; job 2 after 300 ms; elapsed 300 ms
10000 tasks, elapsed 100 ms
timed out
echo: ASYNC
```

### `#[tokio::main]`

`#[tokio::main]` is an attribute macro (chapter 28) that turns `async fn main` into
a normal `main` that starts tokio's multi-threaded runtime and runs the future to
completion.

### `.await` and concurrency

`fetch(1, 200).await` runs `fetch` until it completes, pausing at its own `.await`
on `sleep` without blocking the thread: while one future sleeps, the runtime runs
others. Awaiting two futures one after the other takes 500 ms. **`tokio::join!`**
runs them concurrently within the current task, so both sleep at once: 300 ms total.
(`tokio::select!` waits for the *first* of several futures and drops the others,
which is how you race a result against a shutdown signal.)

### Tasks

**`tokio::spawn(future)`** starts an independent **task**, the async equivalent of a
thread, and returns a `JoinHandle` to `.await` for its result. Ten thousand tasks
each sleeping 100 ms finish in about 100 ms, on a handful of OS threads. Each task
costs a small allocation for its future's state, not a thread stack, which is where
async's scalability comes from.

Spawned tasks may move between the runtime's threads at each `.await`, so their
futures must be **`Send`** and `'static`, like `thread::spawn`'s closures (chapter
24). Holding a non-`Send` value across an `.await` is an error:

```
error: future cannot be sent between threads safely
    | future created by async block is not `Send`
note: future is not `Send` as this value is used across an await
```

for an `Rc` kept alive across `yield_now().await`. Use `Arc`, or drop the value
before the `.await`.

### Timers and I/O

`tokio::time::sleep`, `timeout(duration, future)` (which returns `Err(Elapsed)` if
the future doesn't finish in time, dropping it) and `interval` replace their
blocking equivalents. `tokio::net::{TcpListener, TcpStream, UdpSocket}`,
`tokio::fs` and `tokio::io::{AsyncReadExt, AsyncWriteExt, AsyncBufReadExt}` mirror
`std`'s APIs with `async` methods: the echo server above is chapter 27's, with a
task per connection instead of a thread, and `into_split()` replacing
`try_clone()`.

### Channels and shared state

`tokio::sync` has async versions of chapter 24's tools: `mpsc` (bounded, with
backpressure), `oneshot` (a single reply), `broadcast` (every receiver gets every
message) and `watch` (the latest value), plus `Mutex` and `RwLock` whose `lock()`
is awaited. For data that's locked briefly and never across an `.await`, the
`std::sync::Mutex` is fine and faster.

## The pitfalls

:::watch
**Never block in async code.** `std::thread::sleep`, a blocking `std::fs` read, a
long computation or a `std::sync::Mutex` held across `.await` stop the runtime
thread, and every task scheduled on it stalls. Use the async equivalents, move
CPU-heavy or blocking work to `tokio::task::spawn_blocking`, and keep critical
sections free of `.await`.
:::

- **Cancellation is dropping.** A future that's dropped before completing (by
  `select!`, `timeout`, or an aborted task) simply stops at its last `.await`; its
  locals are dropped (chapter 23). Code between two `.await`s therefore runs
  completely or not at all, but a sequence of awaits can be cut off midway, so keep
  state consistent at every await point.
- **Function colors.** Async functions can call sync ones, but calling an async
  function from sync code needs a runtime (`block_on`). Libraries often offer both
  APIs, or only async.
- **Errors in tasks.** A panic inside a spawned task is caught and returned as an
  `Err` from its `JoinHandle`; if nobody awaits the handle, it's lost. Await your
  handles, or use a `JoinSet`.

:::good Use async for many concurrent waits; use threads for CPU work and simple tools.
```rust-avoid
// a CLI that reads one file and computes a checksum, built on tokio
#[tokio::main]
async fn main() { let data = tokio::fs::read(path).await?; checksum(&data); }
```
```rust-prefer
fn main() { let data = std::fs::read(path)?; checksum(&data); }        // a tool: plain std
// a server with thousands of mostly idle connections: tokio, tasks, timeouts
// CPU-bound parallelism: threads or rayon (chapter 24)
```
Async adds a runtime dependency, longer compile times, `Send` puzzles and harder
debugging. It pays off for network services and concurrent I/O at scale, not for
sequential tools or computation.
:::

:::std
Production async Rust is built on tokio, with `axum` (HTTP), `tonic` (gRPC),
`reqwest` (HTTP client), `sqlx` (databases) and `tracing` (structured logging).
Every external call has a timeout, shutdown is graceful (a `watch` or
`CancellationToken` signal raced with `select!`), blocking work goes to
`spawn_blocking`, channels are bounded, and tasks are tracked in `JoinSet`s. Async
functions in traits are supported directly since Rust 1.75.
:::

## Summary

- An `async fn` returns a future; nothing runs until it's `.await`ed or given to a
  runtime.
- tokio provides the runtime (`#[tokio::main]`), tasks (`tokio::spawn`), timers,
  async I/O and `tokio::sync` channels.
- `join!` runs futures concurrently; `select!` races them; `timeout` bounds one.
- Spawned futures must be `Send + 'static`: no `Rc` or `RefCell` across `.await`.
- Never block a runtime thread; use async APIs or `spawn_blocking`.
- Dropping a future cancels it at its current `.await`.
- Use async for many concurrent I/O waits; threads or rayon for CPU work.

## Exercises & Projects

### Drills

- Call an `async fn` without `.await` and read the warning.
- Await two sleeps in sequence, then with `join!`, and time both.
- Spawn 100 000 tasks that each sleep 1 second, and time it; compare with 100 000 threads (try 10 000 first).
- Hold an `Rc` across an `.await` inside `tokio::spawn` and read the error.
- Call `std::thread::sleep` inside a task and observe other tasks stalling (use `#[tokio::main(flavor = "current_thread")]`).
- Wrap a slow future in `timeout` and handle `Err`.

### Exercises

1. An async port checker: connect to a list of host:port pairs concurrently with a 1-second timeout each, printing results in input order.
2. A rate-limited fetcher: 100 jobs, at most 5 at a time, using a `tokio::sync::Semaphore`.
3. A pipeline of three tasks connected by bounded `mpsc` channels, with backpressure demonstrated by a slow consumer.
4. Graceful shutdown: a server loop that `select!`s between `accept()` and `tokio::signal::ctrl_c()`, then waits for open connections to finish.
5. Port chapter 27's kvserver to tokio and compare the code size and the number of OS threads under 1 000 idle connections.

### ⭐ Project: chat-rs, an async chat server

- **Time:** 2–3 sessions.
- **Roadmap:** the network-server rung of the roadmap; the async counterpart of chapter 27's kvserver.
- **Teaches:** a task per connection, a `broadcast` channel for fan-out, `select!` between reading the socket and receiving broadcasts, nicknames in shared state, timeouts, graceful shutdown, integration tests with real sockets.
- **MVP:**
  - `chat-rs PORT`; clients connect with `nc`, pick a nickname, and every line is broadcast to everyone as `[nick] text`.
  - Commands: `/nick NAME`, `/who`, `/quit`; join and leave messages.
  - Idle clients disconnected after 5 minutes; lines over 4 KiB rejected; Ctrl-C shuts down cleanly, telling clients.
- **Build it step by step:**
  1. `play new rust chat-rs` with tokio; accept connections and echo lines back per task. *Check: two `nc` sessions each get their own echoes.*
  2. Add a `broadcast::channel::<String>(256)`; each connection task gets a `Sender` clone and a `subscribe()`d receiver, and uses `select!` between `lines.next_line()` and `rx.recv()`. *Check: a line from one `nc` appears in the other.*
  3. Add nicknames in an `Arc<Mutex<HashSet<String>>>` (std mutex, never held across `.await`), `/nick` and `/who`. *Check: duplicate nicknames are refused.*
  4. Handle `RecvError::Lagged` (a slow client missed messages) by telling the client and continuing. *Check: a test client that doesn't read for a while gets a "missed N messages" notice.*
  5. Add the idle timeout and line limit. *Check: an idle client is disconnected with a message.*
  6. Add graceful shutdown with `ctrl_c` and a `watch` channel. *Check: Ctrl-C sends every client a goodbye and the process exits with 0.*
  7. Integration tests in `tests/` starting the server on port 0 and connecting several `TcpStream` clients. *Check: broadcast, nick rules and quit are tested.*
- **Extensions:**
  - Rooms (`/join ROOM`) with a broadcast channel per room.
  - A WebSocket front end with `axum`.
  - Load test with 10 000 simulated clients and record memory use.
- **Done when:** many clients chat concurrently, slow clients can't stall others, limits and shutdown are tested, and the README explains why each piece of shared state is safe.
