from sqlalchemy import create_engine, inspect

from database.models import (
    AnaliseAgente1,
    Base,
    Documento,
    Empresa,
    Execucao,
    ParecerFinal,
    get_session,
    init_db,
)


def test_init_db_cria_execucao_e_relacionamentos(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'risk.db'}")
    init_db(engine)
    session = get_session(engine)

    execucao = Execucao(
        etapa_solicitada="all",
        provedor_llm="ollama",
        modelo_llm="llama3",
    )
    empresa = Empresa(nome="WEG")
    documento = Documento(nome_arquivo="2025_1T.pdf", empresa=empresa)
    analise = AnaliseAgente1(
        documento=documento,
        execucao=execucao,
        texto_resumo="Evidência financeira.",
    )
    parecer = ParecerFinal(
        empresa=empresa,
        execucao=execucao,
        texto_parecer="Parecer final.",
        analises=[analise],
    )
    session.add(parecer)
    session.commit()

    assert parecer.analises == [analise]
    assert analise.execucao is execucao
    assert parecer.execucao is execucao
    assert execucao.status == "em_andamento"
    session.close()


def test_init_db_migra_schema_existente(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    Base.metadata.create_all(engine, tables=[
        Empresa.__table__,
        Documento.__table__,
        AnaliseAgente1.__table__,
        ParecerFinal.__table__,
    ])
    session = get_session(engine)
    empresa = Empresa(nome="Empresa legada")
    documento = Documento(nome_arquivo="legado.pdf", empresa=empresa)
    session.add(AnaliseAgente1(
        documento=documento,
        texto_resumo="Resumo legado.",
    ))
    session.add(ParecerFinal(
        empresa=empresa,
        texto_parecer="Parecer legado.",
    ))
    session.commit()
    session.close()

    init_db(engine)
    session = get_session(engine)
    analise = session.query(AnaliseAgente1).one()
    parecer = session.query(ParecerFinal).one()
    execucao = session.query(Execucao).filter_by(etapa_solicitada="legado").one()

    assert analise.id_execucao == execucao.id_execucao
    assert parecer.id_execucao == execucao.id_execucao
    assert "execucoes" in inspect(engine).get_table_names()
    session.close()
