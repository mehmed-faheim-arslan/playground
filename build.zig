const std = @import("std");

/// A project ("try") is a directory under `src/zig/` that contains a
/// `main.zig`. Every such directory is built by `zig build`, runnable via
/// `zig build run -Dtry=<name>`, and tested via `zig build test` (all
/// projects, or only the one named by `-Dtry`).
pub fn build(b: *std.Build) void {
    const target = b.standardTargetOptions(.{});
    const optimize = b.standardOptimizeOption(.{});

    // The set of projects is decided at configure time, whose output zig
    // caches. Declare the directories we scan so that adding or removing a
    // project re-runs this script.
    b.dependOnDirectoryContents(b.path("src/zig"));

    const projects = discoverProjects(b);

    const try_option = b.option([]const u8, "try", "project to build/run/test (a directory name under src/zig/)");

    const test_step = b.step("test", "Run tests (all projects, or the one given by -Dtry)");
    const run_step = b.step("run", "Run a project (requires -Dtry=<name>)");

    const available = if (projects.len == 0)
        "(none)"
    else
        std.mem.join(b.allocator, ", ", projects) catch @panic("OOM");

    var selected: ?usize = null;
    if (try_option) |name| {
        for (projects, 0..) |project, i| {
            if (std.mem.eql(u8, project, name)) {
                selected = i;
                break;
            }
        }
        if (selected == null) {
            const fail = b.addFail(b.fmt(
                "unknown project '{s}'. Usage:\n" ++
                    "  zig build run -Dtry=<name>\n" ++
                    "Available projects: {s}",
                .{ name, available },
            ));
            run_step.dependOn(&fail.step);
            test_step.dependOn(&fail.step);
            return;
        }
    }

    var exes: std.ArrayList(*std.Build.Step.Compile) = .empty;
    for (projects, 0..) |name, i| {
        const exe = b.addExecutable(.{
            .name = name,
            .root_module = b.createModule(.{
                .root_source_file = b.path(b.pathJoin(&.{ "src", "zig", name, "main.zig" })),
                .target = target,
                .optimize = optimize,
            }),
        });
        b.installArtifact(exe);
        exes.append(b.allocator, exe) catch @panic("OOM");

        if (selected == null or selected.? == i) {
            const exe_tests = b.addTest(.{ .root_module = exe.root_module });
            const run_exe_tests = b.addRunArtifact(exe_tests);
            test_step.dependOn(&run_exe_tests.step);
        }
    }

    const found = selected orelse {
        run_step.dependOn(&b.addFail(b.fmt(
            "`zig build run` needs a project. Usage:\n" ++
                "  zig build run -Dtry=<name>\n" ++
                "Available projects: {s}",
            .{available},
        )).step);
        return;
    };

    const run_cmd = b.addRunArtifact(exes.items[found]);
    run_cmd.step.dependOn(b.getInstallStep());
    run_cmd.addPassthruArgs();
    run_step.dependOn(&run_cmd.step);
}

fn discoverProjects(b: *std.Build) [][]const u8 {
    const io = b.graph.io;
    const arena = b.allocator;

    var src_dir = b.root.root_dir.handle.openDir(io, "src/zig", .{ .iterate = true }) catch |err|
        std.debug.panic("failed to open src/zig: {t}", .{err});
    defer src_dir.close(io);

    var projects: std.ArrayList([]const u8) = .empty;
    var it = src_dir.iterate();
    while (true) {
        const entry = it.next(io) catch |err| std.debug.panic("failed to iterate src/zig: {t}", .{err}) orelse break;
        if (entry.kind != .directory) continue;
        if (entry.name.len == 0 or entry.name[0] == '.') continue;
        const dir = src_dir.openDir(io, entry.name, .{}) catch continue;
        dir.access(io, "main.zig", .{}) catch continue;
        b.dependOnDirectoryContents(b.path(b.pathJoin(&.{ "src", "zig", entry.name })));
        projects.append(arena, arena.dupe(u8, entry.name) catch @panic("OOM")) catch @panic("OOM");
    }

    std.mem.sort([]const u8, projects.items, {}, struct {
        fn lessThan(_: void, lhs: []const u8, rhs: []const u8) bool {
            return std.mem.order(u8, lhs, rhs) == .lt;
        }
    }.lessThan);

    return projects.items;
}
