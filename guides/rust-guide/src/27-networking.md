# Networking

## What to expect from this chapter

`std::net` gives Rust programs TCP and UDP sockets with the same `Read`/`Write`
traits as files (chapter 25), so everything you know about buffered I/O applies to
connections. This chapter writes a TCP server and client, handles several clients
with threads, covers the details that make network code robust (framing,
timeouts, partial reads, errors), and points to the ecosystem for HTTP and async.
The project is a key-value server, the core of roadmap #16 (Redis-lite).

## A server and a client

```rust
use std::io::{self, BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::thread;

fn handle(stream: TcpStream) -> io::Result<()> {
    let peer = stream.peer_addr()?;
    let mut writer = stream.try_clone()?;
    for line in BufReader::new(stream).lines() {
        let line = line?;
        writeln!(writer, "{}", line.to_uppercase())?;
    }
    println!("server: {} disconnected", peer.ip());
    Ok(())
}

fn main() -> io::Result<()> {
    let listener = TcpListener::bind("127.0.0.1:0")?;
    let addr = listener.local_addr()?;
    let server = thread::spawn(move || {
        for stream in listener.incoming().take(1) {
            if let Err(e) = stream.and_then(handle) { eprintln!("server: {e}"); }
        }
    });
    let mut client = TcpStream::connect(addr)?;
    let mut reader = BufReader::new(client.try_clone()?);
    for msg in ["hello", "rust"] {
        writeln!(client, "{msg}")?;
        let mut reply = String::new();
        reader.read_line(&mut reply)?;
        print!("client got: {reply}");
    }
    drop(client);
    drop(reader);
    server.join().unwrap();
    match TcpStream::connect("127.0.0.1:1") {
        Err(e) => println!("connect: {:?} {e}", e.kind()),
        Ok(_) => println!("unexpected"),
    }
    Ok(())
}
```

```
client got: HELLO
client got: RUST
server: 127.0.0.1 disconnected
connect: ConnectionRefused Connection refused (os error 111)
```

- **`TcpListener::bind("127.0.0.1:0")`** listens on a port; `:0` asks the OS for a
  free one, which `local_addr()` reports (useful in tests). Bind to `0.0.0.0` to
  accept connections from other machines.
- **`listener.incoming()`** is an iterator of `io::Result<TcpStream>`, one per
  accepted connection. `.take(1)` stops after one, so the example ends.
- **`TcpStream::connect(addr)`** connects. A `TcpStream` implements `Read` and
  `Write`, so `BufReader::new(stream).lines()` reads lines and `writeln!` writes
  them.
- **`try_clone()`** gives a second handle to the same socket, so one can be wrapped
  in a `BufReader` for reading while the other writes.
- The connection closes when the last handle is **dropped**: the server's `lines()`
  loop ends when the client drops both its handles, at the end of the stream.

Errors are `io::Error`s with kinds, like files: `ConnectionRefused` (nothing
listening), `ConnectionReset` and `BrokenPipe` (the peer went away), `TimedOut`,
`WouldBlock`, `AddrInUse`.

## Several clients: a thread per connection

```rust-frag
for stream in listener.incoming() {
    match stream {
        Ok(stream) => { thread::spawn(move || if let Err(e) = handle(stream) { eprintln!("{e}"); }); }
        Err(e) => eprintln!("accept: {e}"),
    }
}
```

Each connection gets a thread that owns its stream (`move`, chapter 20). Shared
state (the project's key-value map) goes in an `Arc<Mutex<...>>` or
`Arc<RwLock<...>>` cloned into each thread (chapter 24). A thread per connection
works well up to a few thousand connections; beyond that, or with many idle
connections, use a thread pool (chapter 24's project) or async (chapter 32).

## Framing: TCP is a byte stream

TCP delivers bytes in order, but **not in the chunks you sent**: one `write` of
100 bytes may arrive as two `read`s of 60 and 40, and two small writes may arrive
together. A protocol needs **framing**, a way to find message boundaries:

- **Lines**: one message per `\n`, read with `BufRead::read_line`. Simple and
  debuggable with `nc`; used by SMTP, Redis's inline protocol and the project.
- **Length prefixes**: a fixed-size header (say a `u32` in big-endian, chapter 31)
  followed by that many bytes, read with `read_exact`. Used by most binary
  protocols.

:::good Read whole frames with `read_line` or `read_exact`, never assume one `read` is one message.
```rust-avoid
let mut buf = [0u8; 1024];
let n = stream.read(&mut buf)?;
let request = std::str::from_utf8(&buf[..n])?;   // may be half a message, or two
```
```rust-prefer
let mut reader = BufReader::new(&stream);
let mut line = String::new();
if reader.read_line(&mut line)? == 0 { return Ok(()); }   // 0 bytes: the peer closed
let request = line.trim_end();
```
`read` returns whatever has arrived. Framing helpers loop until a whole message is
there, and `0` from a read means the connection is closed, not "no data yet".
:::

## Timeouts and limits

A server that waits forever for a slow or malicious client leaks a thread per
stuck connection. Set `stream.set_read_timeout(Some(Duration::from_secs(30)))?`
(reads then fail with `WouldBlock` or `TimedOut`), and limit message sizes: a
`read_line` on a client that never sends `\n` grows its `String` without bound, so
use `reader.by_ref().take(MAX).read_line(...)` or check the length. Never trust
lengths in length-prefixed protocols without a maximum.

## UDP, and the higher levels

`UdpSocket::bind(addr)` with `send_to` and `recv_from` sends independent
datagrams: no connection, no ordering, no retransmission, but each datagram
arrives whole or not at all. DNS, games and metrics use it.

For HTTP, use crates: `reqwest` (client) and `axum` or `hyper` (servers), built on
`tokio` (chapter 32). `std::net` is the right level for learning, for simple
protocols, and for understanding what those crates do.

:::std
Production Rust network services are usually async (`tokio` with `axum`,
`tonic` for gRPC), with timeouts on every operation, size limits on every input,
structured logging (`tracing`), and graceful shutdown. Blocking `std::net` with a
thread per connection is fine for tools and small services. Protocols are
specified with explicit framing and byte order, and parsers are fuzzed (chapter 33).
:::

## Summary

- `TcpListener::bind`, `incoming()`, `TcpStream::connect`; streams are `Read` +
  `Write`; `try_clone()` splits reading and writing; dropping closes.
- `:0` binds a free port; `local_addr()` reports it.
- A thread per connection with `move`, shared state in `Arc<Mutex<_>>`.
- TCP is a byte stream: frame messages by lines or length prefixes; a read of 0
  means closed.
- Set read timeouts and limit message sizes.
- `UdpSocket` for datagrams; `reqwest`, `axum`, `tokio` for HTTP and async.

## Exercises & Projects

### Drills

- Run the example, then connect to its port with `nc 127.0.0.1 PORT` (print the port and loop forever).
- Connect to a port with nothing listening and print the error kind.
- Bind the same port twice and read the error.
- Send two lines in one `write_all` and read them with one `read` on the other side.
- Set a 1-second read timeout and connect with `nc` without typing.
- Send and receive a UDP datagram between two sockets on loopback.

### Exercises

1. A `daytime` server that sends the current time and closes, and a client for it.
2. A chat server: every line from any client is broadcast to all others (`Arc<Mutex<Vec<TcpStream>>>` of write halves).
3. A length-prefixed protocol: `fn write_frame(w: &mut impl Write, payload: &[u8])` and `fn read_frame(r: &mut impl Read, max: u32) -> io::Result<Vec<u8>>`, tested over `Cursor`.
4. A port scanner over a range on localhost with `connect_timeout`, using scoped threads.
5. A minimal HTTP/1.0 server serving one directory's files, with correct `Content-Length` and 404s.

### ⭐ Project: kvserver-rs, a key-value server

- **Time:** 2–3 sessions.
- **Roadmap:** #16, Redis-lite's in-memory key-value server with a simpler line protocol (RESP is an extension); tokio's `mini-redis` is the code to read afterwards (roadmap §16).
- **Teaches:** a line protocol, a thread per connection, shared state in `Arc<RwLock<HashMap>>`, timeouts and limits, integration tests over real sockets, persistence with an append-only log.
- **MVP:**
  - Commands `SET key value`, `GET key`, `DEL key`, `KEYS`, `QUIT`, one per line; replies `OK`, `VALUE ...`, `NOT_FOUND`, `ERR message`.
  - Many clients at once; a 30-second idle timeout; lines over 64 KiB rejected.
  - An append-only log file replayed at startup so data survives restarts.
- **Build it step by step:**
  1. `play new rust kvserver` with a library. *Check: builds.*
  2. Write `enum Command` and `fn parse(line: &str) -> Result<Command, String>`. *Check: unit tests for every command and malformed input.*
  3. Write `struct Store` with `execute(&self, cmd) -> Reply` over an `RwLock<HashMap<String, String>>`. *Check: unit tests without sockets.*
  4. Serve it: bind, a thread per connection, `read_line` with a size limit, replies with `writeln!`. *Check: `nc localhost 7878` works interactively.*
  5. Write integration tests in `tests/` that start the server on port 0 in a thread and connect several clients. *Check: concurrent `SET`s from 8 clients are all visible.*
  6. Add the timeout and the line limit. *Check: an idle client is disconnected; a huge line gets `ERR` and doesn't grow memory.*
  7. Add the append-only log (write before replying; `flush`; replay at startup). *Check: kill and restart the server; the data is still there.*
- **Extensions:**
  - `EXPIRE key seconds` (Redis-lite's TTL).
  - Speak RESP, so `redis-cli` can talk to it.
  - Port it to tokio in chapter 32.
- **Done when:** the protocol and store are unit-tested, integration tests use real sockets, limits and timeouts are tested, and data survives a restart.
