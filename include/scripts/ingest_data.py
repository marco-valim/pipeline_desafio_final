import os
import logging
import requests
import pandas as pd
from sqlalchemy import create_engine, text
import sys
import time # Importamos a biblioteca 'time'

# --- Configuração do Logging ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


# --- Constantes e Configuração ---
# CORREÇÃO: Usando a chave diretamente para garantir a autenticação.
# O ideal em produção seria configurar esta chave como uma Airflow Variable.
API_KEY = "5942cb7cd25ccc77af20be0b80bfc840"
API_URL = "https://api.portaldatransparencia.gov.br/api-de-dados/auxilio-emergencial-beneficiario-por-municipio"
UF_A_BUSCAR = "RO" # Define o estado de Rondônia como alvo

# Configurações do Banco de Dados
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'postgres')
DB_HOST = os.getenv('DB_HOST', 'postgres')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'postgres')

# Configurações da Tabela de Destino
TARGET_SCHEMA = 'raw'
TARGET_TABLE = 'raw_auxilio_emergencial'

def fetch_data_from_api(api_url: str, api_key: str, mes_ano: str, codigo_ibge: str) -> list:
    headers = {'chave-api-dados': api_key}
    params = {'mesAno': mes_ano, 'codigoIbge': codigo_ibge, 'pagina': 1}
    
    logger.info(f"Buscando dados da API para o período {mes_ano} e município {codigo_ibge}")
    
    try:
        response = requests.get(api_url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        if not data:
            logger.warning(f"A API não retornou dados para o período {mes_ano}.")
            return []
        logger.info(f"Sucesso! {len(data)} registros encontrados para {mes_ano}.")
        return data
    except requests.exceptions.RequestException as e:
        logger.error(f"Erro ao chamar a API para o período {mes_ano}: {e}")
        # Em vez de parar tudo, apenas retornamos uma lista vazia e continuamos o loop
        return []

def load_data_to_postgres(data: list, db_conn_str: str, schema: str, table: str):
    if not data:
        logger.warning("Nenhum dado para carregar. O processo será encerrado.")
        return

    engine = create_engine(db_conn_str)
    
    logger.info(f"Conectando ao banco de dados em {DB_HOST}...")
    with engine.connect() as connection:
        try:
            with connection.begin(): # Garante que tudo seja uma única transação
                logger.info(f"Garantindo que o schema '{schema}' exista.")
                connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))

                logger.info(f"Limpando a tabela antiga '{schema}.{table}' se existir.")
                connection.execute(text(f'DROP TABLE IF EXISTS "{schema}"."{table}" CASCADE'))

                df = pd.DataFrame(data)
                logger.info(f"Carregando {len(df)} linhas totais para a tabela '{schema}.{table}'...")

                df.to_sql(
                    name=table,
                    con=connection,
                    schema=schema,
                    if_exists='append', # A tabela já foi dropada, então usamos append
                    index=False
                )
            logger.info("Carga de dados concluída com sucesso!")
        except Exception as e:
            logger.error(f"Erro ao carregar dados para o PostgreSQL: {e}")
            raise


if __name__ == "__main__":
    if not API_KEY:
        raise ValueError("A variável de ambiente 'API_TRANSPARENCIA_KEY' não foi definida.")
    
    logger.info(f"Iniciando ingestão de dados para todos os municípios do estado de {UF_A_BUSCAR}.")
    
    # A chamada para a API de municípios está retornando um erro 403 (Proibido),
    # o que sugere que a chave de API não tem permissão para este endpoint específico.
    # Como uma solução alternativa, usamos uma lista fixa de códigos IBGE para Rondônia.
    codigos_municipios_ro = [
        "1100015", "1100023", "1100031", "1100049", "1100056", "1100064",
        "1100072", "1100080", "1100098", "1100106", "1100114", "1100122",
        "1100130", "1100148", "1100155", "1100189", "1100205", "1100254",
        "1100262", "1100288", "1100296", "1100304", "1100320", "1100338",
        "1100346", "1100379", "1100403", "1100452", "1100502", "1100601",
        "1100700", "1100809", "1100908", "1100924", "1100940", "1101005",
        "1101104", "1101203", "1101302", "1101401", "1101435", "1101450",
        "1101468", "1101476", "1101484", "1101492", "1101500", "1101559",
        "1101609", "1101708", "1101757", "1101807"
    ]
    codigos_municipios = codigos_municipios_ro
    logger.info(f"Usando lista fixa com {len(codigos_municipios)} municípios de Rondônia.")
    
    # Período de validade do benefício (aproximado)
    anos = [2020, 2021]
    todos_os_dados = []

    # Itera sobre cada município encontrado
    for codigo_ibge in codigos_municipios:
        for ano in anos:
            # Em 2020 o auxílio começou em Abril (mês 4)
            start_month = 4 if ano == 2020 else 1
            for mes in range(start_month, 13):
                # Formata o mês para ter dois dígitos, ex: 04, 05, 12
                periodo_consulta = f"{ano}{str(mes).zfill(2)}"
                
                # Chama a API para cada mês e município
                dados_do_mes = fetch_data_from_api(API_URL, API_KEY, periodo_consulta, codigo_ibge)
                
                if dados_do_mes:
                    # Adiciona o período da consulta (YYYYMM) em cada registro para garantir consistência
                    for registro in dados_do_mes:
                        registro['periodo_consulta'] = periodo_consulta
                    todos_os_dados.extend(dados_do_mes)

                # Pausa de 1 segundo para não sobrecarregar a API do governo
                time.sleep(1)

    try:
        if todos_os_dados:
            logger.info(f"Total de {len(todos_os_dados)} registros coletados em todo o período.")
            logger.info("Processando e achatando os dados aninhados...")
            dados_planos = []
            for registro in todos_os_dados:
                registro_plano = {
                    'id': registro.get('id'),
                    # Usa o 'periodo_consulta' que está no formato YYYYMM,
                    # em vez do 'mesDisponibilizacao' da API (MM/YYYY).
                    'mes_disponibilizacao': registro.get('periodo_consulta'),
                    'valor': registro.get('valor'),
                    'numero_parcela': registro.get('numeroParcela'),
                    'situacao': registro.get('situacaoAuxilioEmergencial'),
                    'enquadramento': registro.get('enquadramentoAuxilioEmergencial'),
                    'beneficiario_cpf': registro.get('beneficiario', {}).get('cpfFormatado'),
                    'beneficiario_nis': registro.get('beneficiario', {}).get('nis'),
                    'beneficiario_nome': registro.get('beneficiario', {}).get('nome'),
                    'municipio_cod_ibge': registro.get('municipio', {}).get('codigoIBGE'),
                    'municipio_nome': registro.get('municipio', {}).get('nomeIBGE'),
                    'uf_sigla': registro.get('municipio', {}).get('uf', {}).get('sigla'),
                    'uf_nome': registro.get('municipio', {}).get('uf', {}).get('nome')
                }
                dados_planos.append(registro_plano)

            DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
            load_data_to_postgres(dados_planos, DATABASE_URL, TARGET_SCHEMA, TARGET_TABLE)
        else:
            logger.warning("Nenhum dado foi retornado pela API em todo o período. Processo encerrado sem carga.")
            sys.exit(1)

    except Exception as e:
        logger.error(f"O pipeline de ingestão falhou: {e}")
        sys.exit(1)