
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select valor_total_pago
from "postgres"."public_dbt_user"."mart_pagamentos_por_municipio"
where valor_total_pago is null



  
  
      
    ) dbt_internal_test