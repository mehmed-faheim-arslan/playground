const std = @import("std");
/// Values from ./constraints, provided by the playground's build.zig.
const constraints = @import("constraints");

pub fn main(init: std.process.Init) !void {
    var buffer: [1024]u8 = undefined;
    var stdout_writer: std.Io.File.Writer = .init(.stdout(), init.io, &buffer);
    const stdout = &stdout_writer.interface;

    try stdout.print("{{name}}: memory budget {d} bytes, buffers up to {d} bytes\n", .{
        constraints.max_memory,
        constraints.max_buffer,
    });
    try stdout.flush();
}

test "buffer fits in the memory budget" {
    try std.testing.expect(constraints.max_buffer <= constraints.max_memory);
}
