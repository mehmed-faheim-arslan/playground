# Networking: TCP Servers and Protocols

Rust's standard library includes blocking TCP and UDP. That's all you need
for real servers, and building them blocking-first teaches you what async
runtimes are actually abstracting.

## A TCP echo server

```rust
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::thread;

fn handle(stream: TcpStream) -> std::io::Result<()> {
    let peer = stream.peer_addr()?;
    let mut writer = stream.try_clone()?;          // one handle to read, one to write
    let reader = BufReader::new(stream);
    for line in reader.lines() {
        let line = line?;
        if line == "quit" { break; }
        writeln!(writer, "echo: {line}")?;
    }
    eprintln!("{peer} disconnected");
    Ok(())
}

fn main() -> std::io::Result<()> {
    let listener = TcpListener::bind("127.0.0.1:7878")?;
    eprintln!("listening on {}", listener.local_addr()?);
    for conn in listener.incoming() {
        let stream = conn?;
        thread::spawn(move || {
            if let Err(e) = handle(stream) { eprintln!("error: {e}"); }
        });
    }
    Ok(())
}
```

Test it with `nc 127.0.0.1 7878`. One thread per connection is simple and
works well up to thousands of connections. Beyond that, servers move to
event loops (`epoll` directly, `mio`, or async/tokio). The structure stays
the same: accept, read a request, parse it, respond.

`TcpStream` implements `Read` and `Write`, so everything from the previous
chapter (buffered readers, `read_exact`, `write_all`) applies. Set timeouts
with `set_read_timeout` so a silent client can't hold a thread forever.

## A TCP client

```rust-nocheck
use std::io::{Read, Write};
use std::net::TcpStream;

fn main() -> std::io::Result<()> {
    let mut s = TcpStream::connect("example.com:80")?;
    s.write_all(b"GET / HTTP/1.0\r\nHost: example.com\r\n\r\n")?;
    let mut resp = String::new();
    s.read_to_string(&mut resp)?;
    println!("{}", resp.lines().next().unwrap_or(""));
    Ok(())
}
```

(That's a real HTTP request: HTTP/1.0 is simple enough to type by hand.)

## Framing: the core problem of every protocol

TCP is a **byte stream**, not a stream of messages. One `read` may return
half a message, or three messages at once. Every protocol solves this with
**framing**:

| Framing | Example |
|---|---|
| delimiter | lines ending in `\n` (SMTP, Redis inline commands, the echo server) |
| length prefix | 4-byte big-endian length, then payload (most binary protocols) |
| self-describing | RESP (`*3\r\n$3\r\nSET\r\n...`), HTTP headers + `Content-Length` |

The robust structure is: **read bytes into a buffer, try to parse a complete
frame from the front of the buffer, and if it's incomplete, read more.**
Write the parser as a pure function
`fn parse(buf: &[u8]) -> Result<Option<(Frame, usize)>, ProtocolError>`
(returning the frame and how many bytes it consumed, or `None` if it needs
more). Then you can unit-test it without a socket, including every split
point. Bugs at split points are the classic network-code bug.

```rust
#[derive(Debug, PartialEq)]
enum Frame { Simple(String), Int(i64) }

fn parse(buf: &[u8]) -> Result<Option<(Frame, usize)>, String> {
    let Some(end) = buf.windows(2).position(|w| w == b"\r\n") else { return Ok(None) };
    let line = std::str::from_utf8(&buf[1..end]).map_err(|e| e.to_string())?;
    let frame = match buf.first() {
        Some(b'+') => Frame::Simple(line.to_string()),
        Some(b':') => Frame::Int(line.parse().map_err(|_| "bad int".to_string())?),
        _ => return Err("unknown frame type".into()),
    };
    Ok(Some((frame, end + 2)))
}

#[test]
fn parses_and_handles_splits() {
    let msg = b"+OK\r\n:42\r\n";
    assert_eq!(parse(msg).unwrap(), Some((Frame::Simple("OK".into()), 5)));
    assert_eq!(parse(&msg[5..]).unwrap(), Some((Frame::Int(42), 5)));
    for cut in 0..4 { assert_eq!(parse(&msg[..cut]).unwrap(), None); }   // incomplete
}
```

## UDP

```rust-frag
let sock = std::net::UdpSocket::bind("0.0.0.0:9000")?;
let mut buf = [0u8; 1500];
let (n, from) = sock.recv_from(&mut buf)?;
sock.send_to(&buf[..n], from)?;
```

UDP sends datagrams: each message arrives whole or not at all, possibly out
of order. It's the basis of DNS, games, QUIC, and the LoRa/mesh ideas in
the roadmap.

## Exercises & Projects

### Drills

- Run the echo server and connect from three `nc` sessions at once.
- Write a client that sends a 10 MB line. Does the server cope? Where is the memory going?
- Add `set_read_timeout(Some(Duration::from_secs(10)))` and watch idle clients get dropped.
- Extend the `parse` test to check every split point of a three-frame buffer.
- Fetch `example.com` with the HTTP client above and print the status line and headers.

### Exercises

1. A chat server: every line from one client is broadcast to all others (`Arc<Mutex<Vec<TcpStream>>>` or a channel to a broadcaster thread); `/nick name` command.
2. A static-file HTTP/1.1 server: `GET` only, `Content-Length`, `Content-Type` by extension, 404/400 responses, path traversal (`..`) rejected. Benchmark with `wrk` or `ab`.
3. A length-prefixed binary protocol: client sends `u32` length + JSON payload; server replies the same way. Fuzz the server with random bytes and make sure it never panics.
4. A DNS client: build a query packet by hand (header + QNAME labels), send it over UDP to 1.1.1.1, and parse A records from the reply (codingchallenges "DNS Resolver").
5. A port scanner over a /24 on your own LAN, with a thread pool and connect timeouts. (Only scan machines you own.)

### ⭐ Project: redis-lite (roadmap #16)

- **Time:** ~1 month.
- **Roadmap:** #16 Redis-lite (§12 Stage 5) and codingchallenges "Build Your Own Redis Server".
- **Teaches:** protocol framing, concurrency design, expiry, persistence, benchmarking against the real thing.
- **MVP:**
  - The RESP2 protocol parser as a pure function with split-point tests.
  - Commands: `PING`, `ECHO`, `SET` (with `EX`/`PX`/`NX`/`XX`), `GET`, `DEL`, `EXISTS`, `INCR`/`DECR`, `LPUSH`/`RPUSH`/`LRANGE`, `EXPIRE`/`TTL`.
  - Thread per connection, shared `Arc<Mutex<Db>>` (then try `RwLock` or sharding into N mutexes and measure the difference).
  - Lazy plus periodic expiry (a background thread sampling keys, like Redis does).
  - Works with the real `redis-cli`.
- **Extensions:**
  - Persistence: `SAVE` to an RDB-like snapshot in your own format; an append-only file with replay on startup.
  - Pub/sub (`SUBSCRIBE`, `PUBLISH`).
  - Rewrite the networking on `mio` or tokio and compare throughput at 50 and 5,000 connections.
- **Done when:** `redis-benchmark -t set,get -n 100000` runs against it; results table vs real Redis in the README; protocol fuzzing finds no panics.
