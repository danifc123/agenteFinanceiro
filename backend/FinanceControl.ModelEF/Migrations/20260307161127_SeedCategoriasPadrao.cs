using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

#pragma warning disable CA1814 // Prefer jagged arrays over multidimensional

namespace FinanceControl.ModelEF.Migrations
{
    /// <inheritdoc />
    public partial class SeedCategoriasPadrao : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.InsertData(
                table: "Categorias",
                columns: new[] { "Id", "Nome", "Tipo", "UsuarioId" },
                values: new object[,]
                {
                    { new Guid("11111111-1111-1111-1111-111111111101"), "Alimentação", 1, null },
                    { new Guid("11111111-1111-1111-1111-111111111102"), "Transporte", 1, null },
                    { new Guid("11111111-1111-1111-1111-111111111103"), "Lazer", 1, null },
                    { new Guid("11111111-1111-1111-1111-111111111104"), "Saúde", 1, null },
                    { new Guid("11111111-1111-1111-1111-111111111105"), "Moradia", 1, null },
                    { new Guid("11111111-1111-1111-1111-111111111106"), "Educação", 1, null },
                    { new Guid("11111111-1111-1111-1111-111111111107"), "Salário", 0, null },
                    { new Guid("11111111-1111-1111-1111-111111111108"), "Freelance", 0, null },
                    { new Guid("11111111-1111-1111-1111-111111111109"), "Investimentos", 0, null }
                });
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DeleteData(
                table: "Categorias",
                keyColumn: "Id",
                keyValue: new Guid("11111111-1111-1111-1111-111111111101"));

            migrationBuilder.DeleteData(
                table: "Categorias",
                keyColumn: "Id",
                keyValue: new Guid("11111111-1111-1111-1111-111111111102"));

            migrationBuilder.DeleteData(
                table: "Categorias",
                keyColumn: "Id",
                keyValue: new Guid("11111111-1111-1111-1111-111111111103"));

            migrationBuilder.DeleteData(
                table: "Categorias",
                keyColumn: "Id",
                keyValue: new Guid("11111111-1111-1111-1111-111111111104"));

            migrationBuilder.DeleteData(
                table: "Categorias",
                keyColumn: "Id",
                keyValue: new Guid("11111111-1111-1111-1111-111111111105"));

            migrationBuilder.DeleteData(
                table: "Categorias",
                keyColumn: "Id",
                keyValue: new Guid("11111111-1111-1111-1111-111111111106"));

            migrationBuilder.DeleteData(
                table: "Categorias",
                keyColumn: "Id",
                keyValue: new Guid("11111111-1111-1111-1111-111111111107"));

            migrationBuilder.DeleteData(
                table: "Categorias",
                keyColumn: "Id",
                keyValue: new Guid("11111111-1111-1111-1111-111111111108"));

            migrationBuilder.DeleteData(
                table: "Categorias",
                keyColumn: "Id",
                keyValue: new Guid("11111111-1111-1111-1111-111111111109"));
        }
    }
}
