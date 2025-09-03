
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select beneficiario_nis
from "postgres"."public"."stg_auxilio_emergencial"
where beneficiario_nis is null



  
  
      
    ) dbt_internal_test