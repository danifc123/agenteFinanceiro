using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

#pragma warning disable CA1814 // Prefer jagged arrays over multidimensional

namespace FinanceControl.ModelEF.Migrations
{
    /// <inheritdoc />
    public partial class AddCarteirasModeloInvestimento : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.CreateTable(
                name: "CarteirasModelo",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uuid", nullable: false),
                    Nome = table.Column<string>(type: "character varying(200)", maxLength: 200, nullable: false),
                    Descricao = table.Column<string>(type: "character varying(1000)", maxLength: 1000, nullable: false),
                    PerfilRisco = table.Column<int>(type: "integer", nullable: false),
                    Objetivo = table.Column<int>(type: "integer", nullable: false),
                    PrazoMinAnos = table.Column<int>(type: "integer", nullable: false),
                    PrazoMaxAnos = table.Column<int>(type: "integer", nullable: true)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_CarteirasModelo", x => x.Id);
                });

            migrationBuilder.CreateTable(
                name: "CarteirasModeloClasses",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uuid", nullable: false),
                    CarteiraModeloId = table.Column<Guid>(type: "uuid", nullable: false),
                    ClasseAtivo = table.Column<int>(type: "integer", nullable: false),
                    Percentual = table.Column<decimal>(type: "numeric(5,2)", precision: 5, scale: 2, nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_CarteirasModeloClasses", x => x.Id);
                    table.ForeignKey(
                        name: "FK_CarteirasModeloClasses_CarteirasModelo_CarteiraModeloId",
                        column: x => x.CarteiraModeloId,
                        principalTable: "CarteirasModelo",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Cascade);
                });

            migrationBuilder.InsertData(
                table: "CarteirasModelo",
                columns: new[] { "Id", "Descricao", "Nome", "Objetivo", "PerfilRisco", "PrazoMaxAnos", "PrazoMinAnos" },
                values: new object[,]
                {
                    { new Guid("22222222-2222-2222-2222-222222222201"), "Carteira focada em liquidez e segurança para reserva de emergência em até 2 anos.", "Reserva de emergência conservadora", 0, 0, 2, 0 },
                    { new Guid("22222222-2222-2222-2222-222222222202"), "Carteira equilibrada para objetivos em 3 a 7 anos, combinando renda fixa e um pouco de renda variável.", "Objetivo de médio prazo moderado", 1, 1, 7, 3 },
                    { new Guid("22222222-2222-2222-2222-222222222203"), "Carteira voltada para crescimento de patrimônio no longo prazo (8+ anos), com maior exposição à renda variável.", "Aposentadoria de longo prazo agressiva", 2, 2, null, 8 }
                });

            migrationBuilder.InsertData(
                table: "CarteirasModeloClasses",
                columns: new[] { "Id", "CarteiraModeloId", "ClasseAtivo", "Percentual" },
                values: new object[,]
                {
                    { new Guid("33333333-3333-3333-3333-333333333301"), new Guid("22222222-2222-2222-2222-222222222201"), 2, 70m },
                    { new Guid("33333333-3333-3333-3333-333333333302"), new Guid("22222222-2222-2222-2222-222222222201"), 1, 20m },
                    { new Guid("33333333-3333-3333-3333-333333333303"), new Guid("22222222-2222-2222-2222-222222222201"), 0, 10m },
                    { new Guid("33333333-3333-3333-3333-333333333304"), new Guid("22222222-2222-2222-2222-222222222202"), 1, 40m },
                    { new Guid("33333333-3333-3333-3333-333333333305"), new Guid("22222222-2222-2222-2222-222222222202"), 3, 30m },
                    { new Guid("33333333-3333-3333-3333-333333333306"), new Guid("22222222-2222-2222-2222-222222222202"), 4, 10m },
                    { new Guid("33333333-3333-3333-3333-333333333307"), new Guid("22222222-2222-2222-2222-222222222202"), 5, 15m },
                    { new Guid("33333333-3333-3333-3333-333333333308"), new Guid("22222222-2222-2222-2222-222222222202"), 7, 5m },
                    { new Guid("33333333-3333-3333-3333-333333333309"), new Guid("22222222-2222-2222-2222-222222222203"), 5, 40m },
                    { new Guid("33333333-3333-3333-3333-333333333310"), new Guid("22222222-2222-2222-2222-222222222203"), 6, 25m },
                    { new Guid("33333333-3333-3333-3333-333333333311"), new Guid("22222222-2222-2222-2222-222222222203"), 7, 15m },
                    { new Guid("33333333-3333-3333-3333-333333333312"), new Guid("22222222-2222-2222-2222-222222222203"), 3, 15m },
                    { new Guid("33333333-3333-3333-3333-333333333313"), new Guid("22222222-2222-2222-2222-222222222203"), 1, 5m }
                });

            migrationBuilder.CreateIndex(
                name: "IX_CarteirasModeloClasses_CarteiraModeloId",
                table: "CarteirasModeloClasses",
                column: "CarteiraModeloId");
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropTable(
                name: "CarteirasModeloClasses");

            migrationBuilder.DropTable(
                name: "CarteirasModelo");
        }
    }
}
