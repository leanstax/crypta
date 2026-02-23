CREATE TABLE candles (
    symbol      TEXT,
    interval    TEXT,
    timestamp   BIGINT,
    open        DECIMAL,
    high        DECIMAL,
    low         DECIMAL,
    close       DECIMAL,
    volume      DECIMAL,
    PRIMARY KEY (symbol, interval, timestamp)
);

CREATE TABLE indicators (
    symbol      TEXT,
    interval    TEXT,
    timestamp   BIGINT,
    name        TEXT,
    value       DECIMAL,
    signal      TEXT,
    PRIMARY KEY (symbol, interval, timestamp, name)
);

CREATE TABLE summaries (
    symbol      TEXT,
    interval    TEXT,
    timestamp   BIGINT,
    ma_buy      INT,
    ma_sell     INT,
    ma_neutral  INT,
    ma_overall  TEXT,
    osc_buy     INT,
    osc_sell    INT,
    osc_neutral INT,
    osc_overall TEXT,
    overall     TEXT,
    PRIMARY KEY (symbol, interval, timestamp)
);
