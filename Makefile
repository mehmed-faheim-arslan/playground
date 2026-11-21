CC = gcc
ZIG = zig

CFLAGS = -Wall -Wextra -std=c11 -O2
INCLUDES = -Iinclude -Ilibs

# Default virtual memory limit (bytes) for `make test` on C projects
LIMIT ?= 65536

SRC_DIR = src/c
ZIG_SRC_DIR = src/zig
BIN_DIR = bin

# C projects: directories under src/c containing .c files
C_PROJECTS := $(sort $(notdir $(patsubst %/,%,$(dir $(wildcard $(SRC_DIR)/*/*.c)))))
# Zig projects: directories under src/zig containing a main.zig
ZIG_PROJECTS := $(sort $(notdir $(patsubst %/main.zig,%,$(wildcard $(ZIG_SRC_DIR)/*/main.zig))))

C_TARGETS := $(addprefix $(BIN_DIR)/,$(C_PROJECTS))

PROJECT ?=
KIND ?= c

C_SELECTED := $(filter $(PROJECT),$(C_PROJECTS))
ZIG_SELECTED := $(filter $(PROJECT),$(ZIG_PROJECTS))

.PHONY: all list run test new clean

all: $(C_TARGETS)
ifneq ($(ZIG_PROJECTS),)
	$(ZIG) build
endif
	@echo "C projects:   $(C_PROJECTS)"
	@echo "Zig projects: $(ZIG_PROJECTS)"

$(BIN_DIR):
	mkdir -p $@

define MAKE_PROJECT
$(BIN_DIR)/$(1): $$(wildcard $(SRC_DIR)/$(1)/*.c) $$(wildcard $(SRC_DIR)/$(1)/*.h) | $(BIN_DIR)
	$$(CC) $$(CFLAGS) -I$(SRC_DIR)/$(1) $$(INCLUDES) $$(filter %.c,$$^) -o $$@
endef
$(foreach p,$(C_PROJECTS),$(eval $(call MAKE_PROJECT,$(p))))

list:
	@echo "C projects:"
	@for p in $(C_PROJECTS); do echo "  $$p"; done
	@echo "Zig projects:"
	@for p in $(ZIG_PROJECTS); do echo "  $$p"; done

ifeq ($(words $(C_SELECTED) $(ZIG_SELECTED)),0)
run:
	@echo "Error: unknown or missing project '$(PROJECT)'."
	@echo "Usage: make run PROJECT=<name>"
	@echo "C projects:   $(C_PROJECTS)"
	@echo "Zig projects: $(ZIG_PROJECTS)"
	@exit 1

test:
	@echo "Error: unknown or missing project '$(PROJECT)'."
	@echo "Usage: make test PROJECT=<name>"
	@echo "C projects:   $(C_PROJECTS)"
	@echo "Zig projects: $(ZIG_PROJECTS)"
	@exit 1
else ifneq ($(C_SELECTED),)
run: $(BIN_DIR)/$(PROJECT)
	./$(BIN_DIR)/$(PROJECT)

test: $(BIN_DIR)/$(PROJECT)
	./constraints.sh ./$(BIN_DIR)/$(PROJECT) $(LIMIT)
else
run:
	$(ZIG) build run -Dtry=$(PROJECT)

test:
	$(ZIG) build test -Dtry=$(PROJECT)
endif

new:
ifeq ($(PROJECT),)
	@echo "Usage: make new PROJECT=<name> KIND=c|zig (default: c)"; exit 1
else ifeq ($(filter $(KIND),c zig),)
	@echo "Error: unknown KIND '$(KIND)' (expected c or zig)."; exit 1
else ifneq ($(filter $(PROJECT),$(C_PROJECTS) $(ZIG_PROJECTS)),)
	@echo "Error: project '$(PROJECT)' already exists."; exit 1
else ifeq ($(KIND),zig)
	@mkdir -p "$(ZIG_SRC_DIR)/$(PROJECT)"
	@cp "$(ZIG_SRC_DIR)/demo/main.zig" "$(ZIG_SRC_DIR)/$(PROJECT)/main.zig"
	@echo "Created Zig project '$(PROJECT)' in $(ZIG_SRC_DIR)/$(PROJECT)/"
	@echo "Run it with: make run PROJECT=$(PROJECT)"
else
	@mkdir -p "$(SRC_DIR)/$(PROJECT)"
	@cp templates/main.c templates/constraints.h "$(SRC_DIR)/$(PROJECT)/"
	@sed "s/<project>/$(PROJECT)/g" templates/README.md > "$(SRC_DIR)/$(PROJECT)/README.md"
	@echo "Created C project '$(PROJECT)' in $(SRC_DIR)/$(PROJECT)/"
	@echo "Run it with: make run PROJECT=$(PROJECT)"
endif

clean:
	rm -rf $(BIN_DIR) zig-out .zig-cache
