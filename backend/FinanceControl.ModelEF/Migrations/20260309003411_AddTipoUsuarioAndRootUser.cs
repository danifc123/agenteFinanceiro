using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace FinanceControl.ModelEF.Migrations
{
    /// <inheritdoc />
    public partial class AddTipoUsuarioAndRootUser : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.AddColumn<int>(
                name: "TipoUsuario",
                table: "Usuarios",
                type: "integer",
                nullable: false,
                defaultValue: 0);

            // Usuário Root (único admin do sistema - sem acesso a dados financeiros dos clientes)
            // Senha padrão: Root@123 - alterar no primeiro acesso
            var rootId = "00000000-0000-0000-0000-000000000001";
            var senhaHash = BCrypt.Net.BCrypt.HashPassword("Root@123");
            var hashEscaped = senhaHash.Replace("'", "''");
            migrationBuilder.Sql($"""
                INSERT INTO "Usuarios" ("Id", "Nome", "Email", "SenhaHash", "TipoUsuario", "DataCriacao")
                VALUES ('{rootId}'::uuid, 'Root', 'root@financecontrol.local', '{hashEscaped}', 1, NOW())
                ON CONFLICT ("Email") DO NOTHING
                """);
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.Sql("DELETE FROM \"Usuarios\" WHERE \"Email\" = 'root@financecontrol.local'");
            migrationBuilder.DropColumn(
                name: "TipoUsuario",
                table: "Usuarios");
        }
    }
}
