# VictoriaMetrics Observability Stack

This project sets up a complete observability stack using VictoriaMetrics components (Metrics, Logs, Traces) and Grafana.

## Components

-   **VictoriaMetrics**: Prometheus-compatible metrics storage.
-   **VictoriaLogs**: Log storage and querying.
-   **VictoriaTraces (Jaeger)**: Distributed tracing.
-   **Grafana**: Visualization dashboard.
-   **Demo App**: A Python application generating metrics, logs, and traces.

## Prerequisites

-   Docker
-   Docker Compose

## Getting Started

1.  Start the stack:
    ```bash
    docker-compose up -d
    ```

2.  Access Grafana:
    -   URL: [http://localhost:3001](http://localhost:3001)
    -   Dashboard: **Main Dashboard (Fixed) - Fixed**

## Dashboard Features

The dashboard provides a unified view of Metrics, Logs, and Traces.

### Variables

-   **Service**:
    -   Used for **Metrics** and **Logs**.
    -   Supports **Multi-selection** and **"All"**.
    -   Select "All" to see aggregated metrics and logs from all services.

-   **Trace Service**:
    -   Used specifically for the **Recent Traces** panel.
    -   **Single-selection only** (Required by Jaeger datasource).
    -   Defaults to the first available service.
    -   **Note**: If you select "All" in the main `Service` variable, this will automatically pick a single service to ensure the traces panel shows data. Change this variable manually to view traces for a different service.

-   **Trace ID**:
    -   Enter a specific Trace ID to view its details in the "Selected Trace" panel.
    -   Clicking a Trace ID in the "Recent Traces" table automatically populates this field.

-   **Log Search**:
    -   Filter logs by keyword (e.g., `error`, `exception`).
    -   Supports wildcards (e.g., `*error*`).

## Troubleshooting

-   **"No Data" in Recent Traces**: Ensure `Trace Service` has a valid service selected. It does not support "All".
-   **Logs not showing**: Check if `Log Search` has a restrictive filter. Default is `*`.
