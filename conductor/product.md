# Product Guide: market-ingestor

## Initial Concept
A high-performance exchange data collection service (System Daemon) designed for real-time aggregation of market data (L2 Orderbooks, Trades) from DEXs and Prediction Markets with minimal latency.

## Target Users
- **Algorithmic Traders:** Users requiring low-latency, high-fidelity market data for automated trading strategies.
- **Data Scientists:** Researchers performing historical analysis on DEX liquidity and market behavior.
- **Financial Analysts:** Professionals monitoring real-time trends and sentiment in prediction markets.

## Core Goals
- **Minimal Latency:** Achieve sub-5ms latency from the moment a WebSocket message is received to its ingestion into the database.
- **High Throughput:** Handle a high volume of data, exceeding 5,000 updates per second per CPU core.
- **Unified Data Model:** Provide a standardized, normalized data structure for multiple exchanges (e.g., Hyperliquid, Polymarket) to simplify downstream consumption.

## Key Features
- **Real-time L2 Ingestion:** Support for both full orderbook snapshots and incremental delta updates.
- **QuestDB Integration:** Efficient persistence using Influx Line Protocol (ILP) with specialized support for 2D arrays to store orderbook levels.
- **Local State Management:** Maintaining an in-memory representation of orderbooks for exchanges that only provide delta updates (like Polymarket).

## Non-Functional Requirements
- **Reliability & Resilience:** Robust error handling with exponential backoff for connection management and data integrity checks.
- **Operational Efficiency:** Strict memory management to ensure stability during long-running headless operations.
- **Modern Infrastructure:** Fully containerized using Docker and Docker Compose for easy deployment, scaling, and observability.
