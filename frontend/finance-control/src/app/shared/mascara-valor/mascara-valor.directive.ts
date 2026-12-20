import { Directive, ElementRef, inject } from '@angular/core';
import { NgControl } from '@angular/forms';

const FORMATO = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const MAXIMO_DE_DIGITOS = 13;

/** Só os dígitos contam, lidos como centavos: "4590" vira "45,90". Zero ou nada vira vazio. */
export function mascararValor(texto: string): string {
  const centavos = Number(texto.replace(/\D/g, '').slice(0, MAXIMO_DE_DIGITOS));
  return centavos > 0 ? FORMATO.format(centavos / 100) : '';
}

/** Máscara de reais para campos de valor, com ou sem formulário reativo. */
@Directive({
  selector: 'input[appMascaraValor]',
  standalone: true,
  host: { '(input)': 'aoDigitar()' },
})
export class MascaraValorDirective {
  private campo = inject<ElementRef<HTMLInputElement>>(ElementRef).nativeElement;
  private controle = inject(NgControl, { optional: true, self: true });

  aoDigitar(): void {
    const formatado = mascararValor(this.campo.value);
    this.campo.value = formatado;
    const controle = this.controle?.control;
    if (controle && controle.value !== formatado) controle.setValue(formatado);
  }
}
