"""Validação dos dados de cadastro do provedor de IA (spec ai-provider)."""

import pytest
from pydantic import ValidationError

from app.models.enums import TipoProvedorIA
from app.schemas.ia import ConfiguracaoIARequest

_CHAVE = "sk-chave-secreta-1234"


def _dados(**extras: object) -> dict[str, object]:
    base: dict[str, object] = {
        "provedor": int(TipoProvedorIA.Anthropic),
        "modelo": "modelo-x",
        "chaveApi": _CHAVE,
        "consentimento": True,
    }
    return {**base, **extras}


def _campos_com_erro(erro: ValidationError) -> set[str]:
    return {str(item["loc"][-1]) for item in erro.errors()}


def test_cadastro_valido_em_provedor_nativo_e_aceito() -> None:
    dados = ConfiguracaoIARequest.model_validate(_dados())

    assert dados.provedor is TipoProvedorIA.Anthropic
    assert dados.endereco_base is None
    assert dados.chave_api.get_secret_value() == _CHAVE


@pytest.mark.parametrize("campo", ["modelo", "chaveApi"])
def test_campo_obrigatorio_ausente_informa_qual_campo_falta(campo: str) -> None:
    dados = _dados()
    del dados[campo]

    with pytest.raises(ValidationError) as erro:
        ConfiguracaoIARequest.model_validate(dados)

    assert campo in _campos_com_erro(erro.value)


@pytest.mark.parametrize("campo", ["modelo", "chaveApi"])
def test_campo_em_branco_e_recusado(campo: str) -> None:
    with pytest.raises(ValidationError) as erro:
        ConfiguracaoIARequest.model_validate(_dados(**{campo: "   "}))

    assert campo in _campos_com_erro(erro.value)


def test_cadastro_sem_consentimento_e_recusado() -> None:
    with pytest.raises(ValidationError) as erro:
        ConfiguracaoIARequest.model_validate(_dados(consentimento=False))

    assert "consentimento" in str(erro.value)


def test_cadastro_sem_o_campo_de_consentimento_e_recusado() -> None:
    dados = _dados()
    del dados["consentimento"]

    with pytest.raises(ValidationError):
        ConfiguracaoIARequest.model_validate(dados)


@pytest.mark.parametrize("valor", [9, -1, "outro"])
def test_provedor_fora_da_lista_e_recusado(valor: object) -> None:
    with pytest.raises(ValidationError) as erro:
        ConfiguracaoIARequest.model_validate(_dados(provedor=valor))

    assert "provedor" in _campos_com_erro(erro.value)


def test_provedor_generico_com_endereco_e_aceito() -> None:
    dados = ConfiguracaoIARequest.model_validate(
        _dados(provedor=int(TipoProvedorIA.Generico), enderecoBase="https://api.exemplo.com/v1")
    )

    assert dados.endereco_base == "https://api.exemplo.com/v1"


@pytest.mark.parametrize("endereco", [None, "", "   "])
def test_provedor_generico_sem_endereco_e_recusado_dizendo_que_e_obrigatorio(
    endereco: str | None,
) -> None:
    with pytest.raises(ValidationError) as erro:
        ConfiguracaoIARequest.model_validate(
            _dados(provedor=int(TipoProvedorIA.Generico), enderecoBase=endereco)
        )

    assert "endereço" in str(erro.value)
    assert "obrigatório" in str(erro.value)


@pytest.mark.parametrize(
    "provedor", [TipoProvedorIA.Google, TipoProvedorIA.Anthropic, TipoProvedorIA.OpenAI]
)
def test_provedor_nativo_com_endereco_e_recusado(provedor: TipoProvedorIA) -> None:
    with pytest.raises(ValidationError) as erro:
        ConfiguracaoIARequest.model_validate(
            _dados(provedor=int(provedor), enderecoBase="https://api.exemplo.com")
        )

    assert "endereço" in str(erro.value)


def test_chave_nao_aparece_no_repr_nem_no_texto_do_erro() -> None:
    dados = ConfiguracaoIARequest.model_validate(_dados())
    with pytest.raises(ValidationError) as erro:
        ConfiguracaoIARequest.model_validate(_dados(consentimento=False))

    assert _CHAVE not in repr(dados)
    assert _CHAVE not in str(dados)
    assert _CHAVE not in str(erro.value)


def test_resposta_nao_tem_campo_para_a_chave() -> None:
    from app.schemas.ia import ConfiguracaoIAResponse

    assert not {nome for nome in ConfiguracaoIAResponse.model_fields if "chave" in nome} - {
        "chave_final4"
    }


@pytest.mark.parametrize("modelo", ["a/b", "a?x=1", "..", "a:b", "a b"])
def test_modelo_do_google_com_caracteres_que_alteram_a_url_e_recusado_no_cadastro(
    modelo: str,
) -> None:
    with pytest.raises(ValidationError) as erro:
        ConfiguracaoIARequest.model_validate(
            _dados(provedor=int(TipoProvedorIA.Google), modelo=modelo)
        )

    assert "modelo" in str(erro.value)


@pytest.mark.parametrize("modelo", ["gemini-x.1", "models/gemini-x"])
def test_modelo_do_google_com_nome_normal_e_aceito(modelo: str) -> None:
    dados = ConfiguracaoIARequest.model_validate(
        _dados(provedor=int(TipoProvedorIA.Google), modelo=modelo)
    )

    assert dados.modelo == modelo


def test_modelo_de_outros_provedores_nao_tem_a_restricao_do_google() -> None:
    dados = ConfiguracaoIARequest.model_validate(_dados(modelo="org/modelo:v1"))

    assert dados.modelo == "org/modelo:v1"
