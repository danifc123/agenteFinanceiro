/** Dia do calendário no fuso do navegador, no formato do `<input type="date">` (AAAA-MM-DD).
 * `toISOString()` não serve aqui: ele responde em UTC, que no Brasil já é amanhã depois das 21h. */
export function dataLocal(data: Date): string {
  const mes = String(data.getMonth() + 1).padStart(2, '0');
  const dia = String(data.getDate()).padStart(2, '0');
  return `${data.getFullYear()}-${mes}-${dia}`;
}
