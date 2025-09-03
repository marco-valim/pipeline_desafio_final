
  
    

  create  table "postgres"."public_dbt_user"."mart_pagamentos_por_municipio__dbt_tmp"
  
  
    as
  
  (
    -- Este modelo agrega os dados de staging para análise
with pagamentos_staging as (
    select * from "postgres"."public"."stg_auxilio_emergencial"
)

select
    municipio_cod_ibge,
    municipio_nome,
    uf_sigla,
    mes_ano,
    sum(valor_pago) as valor_total_pago,
    count(distinct beneficiario_nis) as total_beneficiarios,
    avg(valor_pago) as ticket_medio_pago

from pagamentos_staging
group by
    municipio_cod_ibge,
    municipio_nome,
    uf_sigla,
    mes_ano
  );
  