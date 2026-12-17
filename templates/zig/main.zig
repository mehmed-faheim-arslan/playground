const std = @import("std");
/// Values from ./constraints, provided by the playground's build.zig.
const constraints = @import("constraints");

fn countWords(text: []const u8) usize {
    var words = std.mem.tokenizeScalar(u8, text, ' ');
    var count: usize = 0;
    while (words.next() != null) count += 1;
    return count;
}

pub fn main(init: std.process.Init) !void {
    var buffer: [1024]u8 = undefined;
    var stdout_writer: std.Io.File.Writer = .init(.stdout(), init.io, &buffer);
    const stdout = &stdout_writer.interface;

    var args = init.minimal.args.iterate();
    _ = args.skip(); // Program name.
    const text = args.next() orelse "hello world";
    try stdout.print("words: {d}\n", .{countWords(text)});
    try stdout.print("{{name}}: memory budget {d} bytes, buffers up to {d} bytes\n", .{
        constraints.max_memory,
        constraints.max_buffer,
    });
    try stdout.flush();
}

test "buffer fits in the memory budget" {
    try std.testing.expect(constraints.max_buffer <= constraints.max_memory);
}

test "count words separated by spaces" {
    try std.testing.expectEqual(2, countWords("hello world"));
    try std.testing.expectEqual(3, countWords("  one   two  three "));
    try std.testing.expectEqual(0, countWords(""));
    try std.testing.expectEqual(0, countWords("   "));
}
