
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select id_pagamento
from "postgres"."public"."stg_auxilio_emergencial"
where id_pagamento is null



  
  
      
    ) dbt_internal_test