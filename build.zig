const std = @import("std");

/// A project ("try") is a directory under `src/zig/` that contains a
/// `main.zig`. Every such directory is built by `zig build`, runnable via
/// `zig build run -Dtry=<name>`, and tested via `zig build test` (all
/// projects, or only the one named by `-Dtry`). Each project's `constraints`
/// file is importable as `@import("constraints")`.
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
        const module = b.createModule(.{
            .root_source_file = b.path(b.pathJoin(&.{ "src", "zig", name, "main.zig" })),
            .target = target,
            .optimize = optimize,
        });
        module.addOptions("constraints", readConstraints(b, name));
        const exe = b.addExecutable(.{ .name = name, .root_module = module });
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

/// Reads `src/zig/<name>/constraints` into a build options module. Same format
/// as the other languages (see mise-tasks/_lib.sh): `KEY = integer` lines, `#`
/// comments, every key required, NO_MALLOC 0 or 1.
fn readConstraints(b: *std.Build, name: []const u8) *std.Build.Step.Options {
    const path = b.pathJoin(&.{ "src", "zig", name, "constraints" });
    // Re-run configure when the file changes; directory dependencies only
    // track a directory's entries, not the contents of the files in it.
    b.dependOnFileContents(b.path(path));
    const text = b.root.root_dir.handle.readFileAlloc(b.graph.io, path, b.allocator, .limited(64 * 1024)) catch |err|
        std.process.fatal("{s}: {t} (copy templates/constraints)", .{ path, err });

    var max_memory: ?usize = null;
    var max_buffer: ?usize = null;
    var no_malloc: ?bool = null;
    var lines = std.mem.splitScalar(u8, text, '\n');
    while (lines.next()) |raw| {
        const line = std.mem.trim(u8, raw[0 .. std.mem.indexOfScalar(u8, raw, '#') orelse raw.len], " \t\r");
        if (line.len == 0) continue;
        const eq = std.mem.indexOfScalar(u8, line, '=') orelse
            std.process.fatal("{s}: expected KEY = number, got: {s}", .{ path, raw });
        const key = std.mem.trim(u8, line[0..eq], " \t");
        const value = std.fmt.parseInt(usize, std.mem.trim(u8, line[eq + 1 ..], " \t"), 10) catch
            std.process.fatal("{s}: expected KEY = number, got: {s}", .{ path, raw });
        if (std.mem.eql(u8, key, "MAX_MEMORY")) {
            max_memory = value;
        } else if (std.mem.eql(u8, key, "MAX_BUFFER")) {
            max_buffer = value;
        } else if (std.mem.eql(u8, key, "NO_MALLOC")) {
            if (value > 1) std.process.fatal("{s}: NO_MALLOC must be 0 or 1", .{path});
            no_malloc = value == 1;
        } else {
            std.process.fatal("{s}: unknown key {s} (expected MAX_MEMORY, MAX_BUFFER, NO_MALLOC)", .{ path, key });
        }
    }

    const options = b.addOptions();
    options.addOption(usize, "max_memory", max_memory orelse std.process.fatal("{s}: MAX_MEMORY is not set", .{path}));
    options.addOption(usize, "max_buffer", max_buffer orelse std.process.fatal("{s}: MAX_BUFFER is not set", .{path}));
    options.addOption(bool, "no_malloc", no_malloc orelse std.process.fatal("{s}: NO_MALLOC is not set", .{path}));
    return options;
}
