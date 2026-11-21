CC = gcc

CFLAGS = -Wall -Wextra -std=c11 -O2
INCLUDES = -Iinclude -Ilibs

# Default virtual memory limit (bytes) for `make test`
LIMIT ?= 65536

SRC_DIR = src
BIN_DIR = bin

# Projects = directories under src/ that contain .c files
PROJECTS := $(sort $(notdir $(patsubst %/,%,$(dir $(wildcard $(SRC_DIR)/*/*.c)))))
TARGETS := $(addprefix $(BIN_DIR)/,$(PROJECTS))

PROJECT ?=

.PHONY: all list run test new clean

all: $(TARGETS)
	@echo "Built: $(PROJECTS)"

$(BIN_DIR):
	mkdir -p $@

define MAKE_PROJECT
$(BIN_DIR)/$(1): $$(wildcard $(SRC_DIR)/$(1)/*.c) $$(wildcard $(SRC_DIR)/$(1)/*.h) | $(BIN_DIR)
	$$(CC) $$(CFLAGS) -I$(SRC_DIR)/$(1) $$(INCLUDES) $$(filter %.c,$$^) -o $$@
endef
$(foreach p,$(PROJECTS),$(eval $(call MAKE_PROJECT,$(p))))

list:
	@echo "Available projects:"
	@for p in $(PROJECTS); do echo "  $$p"; done

ifeq ($(filter $(PROJECT),$(PROJECTS)),)
run:
	@echo "Error: unknown or missing project '$(PROJECT)'."
	@echo "Usage: make run PROJECT=<name>"
	@echo "Available: $(PROJECTS)"
	@exit 1

test:
	@echo "Error: unknown or missing project '$(PROJECT)'."
	@echo "Usage: make test PROJECT=<name>"
	@echo "Available: $(PROJECTS)"
	@exit 1
else
run: $(BIN_DIR)/$(PROJECT)
	./$(BIN_DIR)/$(PROJECT)

test: $(BIN_DIR)/$(PROJECT)
	./constraints.sh ./$(BIN_DIR)/$(PROJECT) $(LIMIT)
endif

new:
ifeq ($(PROJECT),)
	@echo "Usage: make new PROJECT=<name>"; exit 1
else
	@if [ -d "$(SRC_DIR)/$(PROJECT)" ]; then \
		echo "Error: project '$(PROJECT)' already exists."; \
		exit 1; \
	fi
	@mkdir -p "$(SRC_DIR)/$(PROJECT)"
	@cp templates/main.c templates/constraints.h "$(SRC_DIR)/$(PROJECT)/"
	@echo "Created project '$(PROJECT)' in $(SRC_DIR)/$(PROJECT)/"
	@echo "Run it with: make run PROJECT=$(PROJECT)"
endif

clean:
	rm -rf $(BIN_DIR)
