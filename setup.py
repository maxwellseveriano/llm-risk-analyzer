from core.config import carregar_config
from database.models import get_engine, init_db

if __name__ == "__main__":
    print("Carregando configurações...")
    config = carregar_config()
    
    print("Conectando ao banco de dados...")
    engine = get_engine(config)
    
    print("Criando as tabelas (caso não existam)...")
    init_db(engine)
    
    print("✅ Sucesso! O banco de dados está pronto para o TCC.")