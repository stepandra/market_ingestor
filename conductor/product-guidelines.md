# Product Guidelines: market-ingestor

## Development Philosophy
- **Performance-First:** This project prioritizes execution speed, low latency, and high throughput. Architectural and implementation decisions should favor the most efficient path for data from source to sink.

## Performance Optimization Standards
- **Zero-Copy Architecture:** Implementation should minimize data copying. Utilize memory views, generators, and in-place updates where possible to reduce CPU and memory overhead.
- **High-Speed Serialization:** `orjson` is the mandatory library for all JSON operations. Standard Python `json` library should be avoided in the data pipeline.
- **Advanced Event Loop:** All asynchronous operations must be managed by `uvloop`. This ensures the highest possible I/O performance for WebSocket and network operations.

## Reliability and Stability Guidelines
- **Graceful Degradation & Recovery:** The system must implement resilient reconnection logic using exponential backoff. It should be capable of recovering from transient network or database interruptions without human intervention.
- **Fail-Fast Initialization:** The service must validate all configurations and critical dependencies (e.g., database connectivity, API key accessibility) at startup. If a critical component is missing or misconfigured, the service should terminate immediately with a clear error message.
- **Robust Data Pipeline:** Minor parsing errors or malformed messages from specific exchange channels should be handled gracefully. Log the incident with sufficient detail for debugging, but ensure the rest of the ingestion pipeline remains active.

## Code and Maintenance
- **Headless Optimization:** As a system daemon, the service must be designed for long-running stability. This includes strict avoidance of memory leaks and efficient logging that provides operational visibility without becoming a performance bottleneck.
