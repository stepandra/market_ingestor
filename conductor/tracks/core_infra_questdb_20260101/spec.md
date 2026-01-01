# Specification: core_infra_questdb_20260101

## Overview
This track focuses on establishing the core infrastructure and the high-performance data persistence layer for the `market-ingestor`. The primary objective is to implement a robust QuestDB writer capable of handling the specialized `DOUBLE[][]` array format required for orderbook snapshots via the Influx Line Protocol (ILP).

## Infrastructure Requirements
- **Containerization:** A `docker-compose.yml` file must be created to manage QuestDB (version 7.4+) and its dependencies.
- **QuestDB Configuration:** Ensure WAL (Write-Ahead Logging) is enabled for the `market_books` and `market_trades` tables.
- **Python Environment:** Setup a Python 3.11+ environment with `uvloop` and `orjson`.

## Core Components

### 1. Project Skeleton
- **Entry Point:** A `main.py` that initializes the `uvloop` event loop and handles graceful shutdowns.
- **Logging:** High-performance asynchronous logging (e.g., using `structlog` or a fast standard logging setup).
- **Configuration:** A central configuration module to read environment variables and `config.toml`.

### 2. QuestDB Writer (ILP)
- **ILP Sender:** Implementation of an ILP over TCP client.
- **2D Array Support:** 
    - QuestDB 7.4+ supports `DOUBLE[][]` arrays in ILP.
    - The writer must correctly format Python lists of floats into the string representation expected by QuestDB's ILP implementation for these arrays.
- **Batching & Buffering:**
    - Implement a buffering mechanism to batch multiple updates into a single TCP send operation.
    - Configurable `flush_interval` and `batch_size`.
- **Error Handling:**
    - Connection retry logic with exponential backoff.
    - Validation of data types before transmission.

## Data Models (QuestDB Schema)

### `market_books`
- `ts`: Timestamp (nanoseconds)
- `exchange`: Symbol
- `pair`: Symbol
- `seq_id`: Long
- `bids`: DOUBLE[][]
- `asks`: DOUBLE[][]

### `market_trades`
- `ts`: Timestamp (nanoseconds)
- `exchange`: Symbol
- `pair`: Symbol
- `side`: Symbol
- `price`: Double
- `amount`: Double
- `cost`: Double

## Acceptance Criteria
- [ ] QuestDB is running and accessible via Docker Compose.
- [ ] Application successfully initializes with `uvloop`.
- [ ] QuestDB writer can successfully insert a test orderbook snapshot with 2D arrays.
- [ ] QuestDB writer can successfully insert a test trade record.
- [ ] Unit tests for 2D array formatting achieve 100% coverage.
- [ ] Integration tests verify end-to-end flow from writer to QuestDB.
