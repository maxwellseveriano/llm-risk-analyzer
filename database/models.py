import datetime

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    create_engine,
    inspect,
    text,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()

parecer_analise = Table(
    "parecer_analise",
    Base.metadata,
    Column(
        "id_parecer",
        ForeignKey("pareceres_finais.id_parecer"),
        primary_key=True,
    ),
    Column(
        "id_analise",
        ForeignKey("analises_agente1.id_analise"),
        primary_key=True,
    ),
)


class Execucao(Base):
    __tablename__ = "execucoes"

    id_execucao = Column(Integer, primary_key=True, autoincrement=True)
    data_inicio = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    data_fim = Column(DateTime)
    status = Column(String(20), nullable=False, default="em_andamento")
    etapa_solicitada = Column(String(10), nullable=False, default="all")
    provedor_llm = Column(String(50))
    modelo_llm = Column(String(100))
    mensagem_erro = Column(Text)

    analises = relationship("AnaliseAgente1", back_populates="execucao")
    pareceres = relationship("ParecerFinal", back_populates="execucao")


class Empresa(Base):
    __tablename__ = "empresas"

    id_empresa = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(100), nullable=False, unique=True)

    documentos = relationship("Documento", back_populates="empresa")
    pareceres = relationship("ParecerFinal", back_populates="empresa")


class Documento(Base):
    __tablename__ = "documentos"

    id_documento = Column(Integer, primary_key=True, autoincrement=True)
    id_empresa = Column(Integer, ForeignKey("empresas.id_empresa"), nullable=False)
    nome_arquivo = Column(String(255), nullable=False)

    empresa = relationship("Empresa", back_populates="documentos")
    analises = relationship("AnaliseAgente1", back_populates="documento")


class AnaliseAgente1(Base):
    __tablename__ = "analises_agente1"

    id_analise = Column(Integer, primary_key=True, autoincrement=True)
    id_documento = Column(Integer, ForeignKey("documentos.id_documento"), nullable=False)
    id_execucao = Column(Integer, ForeignKey("execucoes.id_execucao"))
    texto_resumo = Column(Text, nullable=False)
    data_processamento = Column(DateTime, default=datetime.datetime.utcnow)

    documento = relationship("Documento", back_populates="analises")
    execucao = relationship("Execucao", back_populates="analises")
    pareceres = relationship(
        "ParecerFinal",
        secondary=parecer_analise,
        back_populates="analises",
    )


class ParecerFinal(Base):
    __tablename__ = "pareceres_finais"

    id_parecer = Column(Integer, primary_key=True, autoincrement=True)
    id_empresa = Column(Integer, ForeignKey("empresas.id_empresa"), nullable=False)
    id_execucao = Column(Integer, ForeignKey("execucoes.id_execucao"))
    texto_parecer = Column(Text, nullable=False)
    data_geracao = Column(DateTime, default=datetime.datetime.utcnow)

    empresa = relationship("Empresa", back_populates="pareceres")
    execucao = relationship("Execucao", back_populates="pareceres")
    analises = relationship(
        "AnaliseAgente1",
        secondary=parecer_analise,
        back_populates="pareceres",
    )


def get_engine(config):
    db_url = config.get("database", {}).get("url", "sqlite:///risk_analysis.db")
    return create_engine(db_url, echo=False)


def _add_column_if_missing(connection, table_name, column_name, definition):
    columns = {
        column["name"]
        for column in inspect(connection).get_columns(table_name)
    }
    if column_name not in columns:
        connection.execute(
            text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}")
        )


def _migrate_existing_database(engine):
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    if "analises_agente1" in tables:
        with engine.begin() as connection:
            _add_column_if_missing(
                connection,
                "analises_agente1",
                "id_execucao",
                "INTEGER REFERENCES execucoes(id_execucao)",
            )
    if "pareceres_finais" in tables:
        with engine.begin() as connection:
            _add_column_if_missing(
                connection,
                "pareceres_finais",
                "id_execucao",
                "INTEGER REFERENCES execucoes(id_execucao)",
            )


def _link_legacy_records(engine):
    with engine.begin() as connection:
        legacy_execution = connection.execute(
            text(
                "SELECT id_execucao FROM execucoes "
                "WHERE etapa_solicitada = 'legado' LIMIT 1"
            )
        ).scalar()

        has_unlinked_records = connection.execute(
            text(
                "SELECT EXISTS ("
                "SELECT 1 FROM analises_agente1 WHERE id_execucao IS NULL "
                "UNION ALL "
                "SELECT 1 FROM pareceres_finais WHERE id_execucao IS NULL"
                ")"
            )
        ).scalar()

        if not has_unlinked_records:
            return

        if legacy_execution is None:
            legacy_execution = connection.execute(
                text(
                    "INSERT INTO execucoes "
                    "(data_inicio, data_fim, status, etapa_solicitada) "
                    "VALUES (:now, :now, 'concluida', 'legado')"
                ),
                {"now": datetime.datetime.utcnow()},
            ).lastrowid

        connection.execute(
            text(
                "UPDATE analises_agente1 SET id_execucao = :id "
                "WHERE id_execucao IS NULL"
            ),
            {"id": legacy_execution},
        )
        connection.execute(
            text(
                "UPDATE pareceres_finais SET id_execucao = :id "
                "WHERE id_execucao IS NULL"
            ),
            {"id": legacy_execution},
        )


def init_db(engine):
    Base.metadata.create_all(engine)
    _migrate_existing_database(engine)
    Base.metadata.create_all(engine)
    _link_legacy_records(engine)


def get_session(engine):
    Session = sessionmaker(bind=engine)
    return Session()
