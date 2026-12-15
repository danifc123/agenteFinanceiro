"""Configuração das chaves de criptografia da IA: quando a funcionalidade fica habilitada."""

from cryptography.fernet import Fernet

from app.config import Settings

_CHAVE_JWT = "chave-de-teste-com-pelo-menos-32-caracteres!"


def _settings(chaves: str | None) -> Settings:
    campos: dict[str, str] = {
        "database_url": "sqlite+aiosqlite:///:memory:",
        "jwt_key": _CHAVE_JWT,
    }
    if chaves is not None:
        campos["ia_chaves_criptografia"] = chaves
    return Settings(_env_file=None, **campos)  # type: ignore[arg-type]


def test_ia_desabilitada_quando_a_variavel_nao_foi_definida() -> None:
    settings = _settings(None)

    assert settings.ia_habilitada is False
    assert settings.ia_chaves == []


def test_ia_desabilitada_quando_a_variavel_esta_vazia_ou_so_com_espacos() -> None:
    assert _settings("").ia_habilitada is False
    assert _settings("   ").ia_habilitada is False


def test_ia_habilitada_com_uma_chave_fernet_valida() -> None:
    chave = Fernet.generate_key().decode()

    settings = _settings(chave)

    assert settings.ia_habilitada is True
    assert settings.ia_chaves == [chave]


def test_ia_habilitada_com_varias_chaves_preserva_a_ordem_e_ignora_espacos() -> None:
    primaria = Fernet.generate_key().decode()
    antiga = Fernet.generate_key().decode()

    settings = _settings(f" {primaria} , {antiga} ")

    assert settings.ia_habilitada is True
    assert settings.ia_chaves == [primaria, antiga]


def test_ia_desabilitada_quando_a_unica_chave_e_invalida() -> None:
    assert _settings("isto-nao-e-uma-chave-fernet").ia_habilitada is False


def test_ia_desabilitada_quando_uma_das_chaves_e_invalida() -> None:
    valida = Fernet.generate_key().decode()

    assert _settings(f"{valida},invalida").ia_habilitada is False


def test_chave_invalida_nao_aparece_na_representacao_das_configuracoes() -> None:
    chave = Fernet.generate_key().decode()

    settings = _settings(chave)

    assert chave not in repr(settings)
    assert chave not in str(settings)
