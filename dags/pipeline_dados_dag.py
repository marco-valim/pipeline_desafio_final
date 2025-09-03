from __future__ import annotations

import pendulum

from airflow.models.dag import DAG
from airflow.operators.bash import BashOperator

# O diretório do projeto dbt continua o mesmo
DBT_PROJECT_DIR = "${AIRFLOW_HOME}/dbt_project"

with DAG(
    dag_id="pipeline_governanca_dados_v1",
    start_date=pendulum.datetime(2025, 8, 23, tz="America/Sao_Paulo"),
    schedule="@daily",
    catchup=False,
    tags=["TCC", "dbt", "governanca"],
    doc_md="""
    ### Pipeline de Dados com Qualidade e Governança Automatizadas
    ... (sua documentação) ...
    """,
) as dag:
    ingest_task = BashOperator(
        task_id="ingestao_dados_transparencia",
        bash_command="python ${AIRFLOW_HOME}/include/scripts/ingest_data.py",
    )

    # Tarefa 2: Executar os modelos dbt (COM A CORREÇÃO)
    dbt_run_task = BashOperator(
        task_id="executar_modelos_dbt",
        # Adicionamos --profiles-dir . para dizer ao dbt para procurar o profiles.yml aqui
        bash_command=f"cd {DBT_PROJECT_DIR} && dbt run --profiles-dir .",
    )

    # Tarefa 3: Executar os testes de qualidade do dbt (COM A CORREÇÃO)
    dbt_test_task = BashOperator(
        task_id="validar_qualidade_dbt",
        # Adicionamos --profiles-dir . aqui também
        bash_command=f"cd {DBT_PROJECT_DIR} && dbt test --profiles-dir .",
    )

    ingest_task >> dbt_run_task >> dbt_test_task