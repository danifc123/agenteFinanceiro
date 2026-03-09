namespace FinanceControl.Model;

/// <summary>
/// Tipo do usuário: Normal (cliente) ou Root (administrador do sistema, sem acesso a dados financeiros dos clientes).
/// </summary>
public enum TipoUsuario
{
    Normal = 0,
    Root = 1
}
