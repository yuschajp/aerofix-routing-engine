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
