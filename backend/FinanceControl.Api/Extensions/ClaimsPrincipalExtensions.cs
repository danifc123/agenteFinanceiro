using System.Security.Claims;

namespace FinanceControl.Api.Extensions;

public static class ClaimsPrincipalExtensions
{
    public static Guid? GetUsuarioId(this ClaimsPrincipal? user)
    {
        var sub = user?.FindFirstValue(ClaimTypes.NameIdentifier) ?? user?.FindFirstValue("sub");
        return Guid.TryParse(sub, out var id) ? id : null;
    }

    public static bool IsRoot(this ClaimsPrincipal? user)
    {
        var tipo = user?.FindFirstValue("tipo_usuario");
        return tipo == "1"; // TipoUsuario.Root
    }
}
