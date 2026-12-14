REVISION := $(shell git rev-parse HEAD)

TESTFLAGS := -v -race -short
GOOS ?= linux
GOARCH ?= amd64
LDFLAGS := -s -w

all: build-cli

build-cli:
	GOOS=${GOOS} GOARCH=${GOARCH} go build -ldflags="${LDFLAGS}"
