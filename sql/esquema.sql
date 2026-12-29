-- Instalação em um banco NOVO e vazio. As três tabelas reproduzem o esquema existente.
BEGIN;

CREATE TABLE public.empresas (
    id serial PRIMARY KEY,
    nome varchar(100) NOT NULL,
    setor varchar(100),
    cidade varchar(100)
);

CREATE TABLE public.motores (
    id serial PRIMARY KEY,
    empresa_id integer NOT NULL,
    codigo_motor varchar(30) NOT NULL,
    CONSTRAINT fk_motor_empresa FOREIGN KEY (empresa_id) REFERENCES public.empresas(id),
    CONSTRAINT uk_motor_empresa UNIQUE (empresa_id, codigo_motor)
);

CREATE TABLE public.medicoes (
    id serial PRIMARY KEY,
    motor_id integer NOT NULL,
    data_hora timestamptz NOT NULL,
    temperatura_c numeric(6,2),
    vibracao_mm_s numeric(6,2),
    corrente_a numeric(8,2),
    tensao_v numeric(8,2),
    rotacao_rpm numeric(10,2),
    horas_operacao numeric(12,2) NOT NULL,
    falha boolean NOT NULL DEFAULT false,
    CONSTRAINT fk_medicao_motor FOREIGN KEY (motor_id) REFERENCES public.motores(id)
);

GRANT SELECT, INSERT, UPDATE, DELETE ON public.empresas, public.motores TO industry_user;
GRANT USAGE ON SEQUENCE public.empresas_id_seq, public.motores_id_seq TO industry_user;
GRANT SELECT ON public.medicoes TO industry_user;

COMMIT;
