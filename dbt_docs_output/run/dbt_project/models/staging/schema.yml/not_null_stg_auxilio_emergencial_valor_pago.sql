
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select valor_pago
from "postgres"."public"."stg_auxilio_emergencial"
where valor_pago is null



  
  
      
    ) dbt_internal_test