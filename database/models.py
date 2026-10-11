import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()

class Empresa(Base):
    __tablename__ = 'empresas'
    id_empresa = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(100), nullable=False, unique=True)
    
    documentos = relationship("Documento", back_populates="empresa")
    pareceres = relationship("ParecerFinal", back_populates="empresa")

class Documento(Base):
    __tablename__ = 'documentos'
    id_documento = Column(Integer, primary_key=True, autoincrement=True)
    id_empresa = Column(Integer, ForeignKey('empresas.id_empresa'), nullable=False)
    nome_arquivo = Column(String(255), nullable=False)
    
    empresa = relationship("Empresa", back_populates="documentos")
    analises = relationship("AnaliseAgente1", back_populates="documento")

class AnaliseAgente1(Base):
    __tablename__ = 'analises_agente1'
    id_analise = Column(Integer, primary_key=True, autoincrement=True)
    id_documento = Column(Integer, ForeignKey('documentos.id_documento'), nullable=False)
    texto_resumo = Column(Text, nullable=False)
    data_processamento = Column(DateTime, default=datetime.datetime.utcnow)
    
    documento = relationship("Documento", back_populates="analises")

class ParecerFinal(Base):
    __tablename__ = 'pareceres_finais'
    id_parecer = Column(Integer, primary_key=True, autoincrement=True)
    id_empresa = Column(Integer, ForeignKey('empresas.id_empresa'), nullable=False)
    texto_parecer = Column(Text, nullable=False)
    data_geracao = Column(DateTime, default=datetime.datetime.utcnow)
    
    empresa = relationship("Empresa", back_populates="pareceres")

# Funções auxiliares de conexão
def get_engine(config):
    db_url = config.get("database", {}).get("url", "sqlite:///risk_analysis.db")
    return create_engine(db_url, echo=False)

def init_db(engine):
    Base.metadata.create_all(engine)

def get_session(engine):
    Session = sessionmaker(bind=engine)
    return Session()