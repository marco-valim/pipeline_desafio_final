
  
    

  create  table "postgres"."public"."stg_auxilio_emergencial__dbt_tmp"
  
  
    as
  
  (
    -- models/staging/stg_auxilio_emergencial.sql

with fonte_de_dados as (
    select * from "postgres"."raw"."raw_auxilio_emergencial"
),
dados_renomeados_e_tipados as (
    select
        id as id_pagamento,
        mes_disponibilizacao as mes_ano,
        municipio_cod_ibge,
        municipio_nome,
        beneficiario_nis,
        beneficiario_cpf,
        beneficiario_nome,
        cast(valor as numeric(10, 2)) as valor_pago,
        uf_sigla,
        uf_nome,
        situacao,
        enquadramento,
        numero_parcela
    from fonte_de_dados
)
select * from dados_renomeados_e_tipados
  );
  