# AeroFIX: High-Throughput FIX Protocol Engine & Smart Order Router (SOR)

A front-office electronic trading infrastructure framework written in Python. The platform decodes low-latency institutional FIX (Financial Information eXchange) Protocol wire messages, maintains an internal state machine for real-time order lifecycle tracking, and implements a Smart Order Router (SOR) to sweep fragmented liquidity pools (Dark Pools, Lit Exchanges, and Wholesale Market Makers) to capture optimal blended Volume-Weighted Average Price (VWAP) execution.

## 🏗️ Architectural Infrastructure

The framework intercepts institutional order payloads, deserializes the tag-value bytes, and routes split tranches based on a strict price-time priority matrix:

```mermaid
graph TD
    classDef wire fill:#eceff1,stroke:#607d8b,stroke-width:2px;
    classDef engine fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef venue fill:#fff3e0,stroke:#ffb74d,stroke-width:2px;

    A["Raw Inbound FIX String<br>'8=FIX.4.2|35=D|11=ORD_99...'"] --> B(FIX Message Parser Core)
    B --> C{Order State Tracker<br>Status: PENDING_NEW}
    C --> D[Smart Order Router Engine]
    
    D --> E["Sweep 1: DARK_POOL_BETA<br>15k @ $182.40"]
    D --> F["Sweep 2: LIT_EXCHANGE_ALPHA<br>30k @ $182.45"]
    D --> G["Sweep 3: WHOLESALE_FALLBACK<br>5k @ $182.50"]
    
    E & F & G --> H(Vector Blended VWAP Reconciler)
    H --> I["Outbound Execution Report Generated<br>'35=8 | AvgPx: $182.44'"]

    class A wire;
    class B,C,D,H engine;
    class E,F,G,I venue;
