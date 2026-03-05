# variables
REGISTRY = ghcr.io/cowliquid/shazam-api
VERSION = latest

.phony: build push

build:
	docker buildx build \
		--platform linux/amd64 \
		--platform linux/arm64 \
		-f docker/Dockerfile \
		-t $(REGISTRY):$(VERSION) \
		-t $(REGISTRY):latest .

up:
	docker compose -f compose.yaml up -d

down:
	docker compose -f compose.yaml down

push:
	docker push $(REGISTRY):$(VERSION)