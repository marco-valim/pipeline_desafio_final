
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select municipio_cod_ibge
from "postgres"."public_dbt_user"."mart_pagamentos_por_municipio"
where municipio_cod_ibge is null



  
  
      
    ) dbt_internal_test