CREATE TABLE candles (
    symbol      VARCHAR(20),
    "interval"  VARCHAR(10),
    "timestamp" BIGINT,
    "open"      DOUBLE,
    high        DOUBLE,
    low         DOUBLE,
    "close"     DOUBLE,
    volume      DOUBLE,
    PRIMARY KEY (symbol, "interval", "timestamp")
);

CREATE TABLE indicators (
    symbol      VARCHAR(20),
    "interval"  VARCHAR(10),
    "timestamp" BIGINT,
    name        VARCHAR(50),
    "value"     DOUBLE,
    signal      VARCHAR(20),
    PRIMARY KEY (symbol, "interval", "timestamp", name)
);

CREATE TABLE summaries (
    symbol      VARCHAR(20),
    "interval"  VARCHAR(10),
    "timestamp" BIGINT,
    ma_buy      INT,
    ma_sell     INT,
    ma_neutral  INT,
    ma_overall  VARCHAR(20),
    osc_buy     INT,
    osc_sell    INT,
    osc_neutral INT,
    osc_overall VARCHAR(20),
    overall     VARCHAR(20),
    PRIMARY KEY (symbol, "interval", "timestamp")
);
