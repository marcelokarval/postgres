CREATE SCHEMA IF NOT EXISTS lab;
CREATE TABLE IF NOT EXISTS lab.fixture (id uuid PRIMARY KEY, payload jsonb NOT NULL, created_at timestamptz NOT NULL);
INSERT INTO lab.fixture VALUES ('00000000-0000-4000-8000-000000000001', '{"source":"synthetic","value":1}', '2024-01-01T00:00:00Z') ON CONFLICT (id) DO NOTHING;
