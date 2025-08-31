BEGIN;

CREATE SCHEMA IF NOT EXISTS public;

CREATE TABLE IF NOT EXISTS public.users (
    id integer NOT NULL,
    name text NOT NULL,
    email text NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS public.orders (
    id integer NOT NULL,
    user_id integer NOT NULL,
    amount double precision NOT NULL,
    created_at timestamp without time zone NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY (user_id ) REFERENCES public.users(id)
);

INSERT INTO public.users (id, name, email) VALUES
  (1, 'Ana', 'ana@example.com'),
  (2, 'Bruno', 'bruno@example.com'),
  (3, 'Carla', 'carla@example.com');

INSERT INTO public.orders (id, user_id, amount, created_at) VALUES
  (101, 1, 120.5, '2024-06-01 10:00:00'),
  (102, 2, 85.0, '2024-06-02 12:30:00'),
  (103, 1, 42.0, '2024-06-03 09:15:00');

COMMIT;
