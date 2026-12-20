import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { MascaraValorDirective, mascararValor } from './mascara-valor.directive';

@Component({
  standalone: true,
  imports: [ReactiveFormsModule, MascaraValorDirective],
  template: '<input type="text" appMascaraValor [formControl]="valor" />',
})
class Hospedeiro {
  valor = new FormControl('');
}

describe('mascararValor', () => {
  it.each([
    ['', ''],
    ['abc', ''],
    ['4', '0,04'],
    ['45', '0,45'],
    ['4590', '45,90'],
    ['123456', '1.234,56'],
    ['45,90', '45,90'],
    ['R$ 1.234,56', '1.234,56'],
    ['45,90a', '45,90'],
    ['-4590', '45,90'],
    ['000', ''],
  ])('%j vira %j', (entrada, esperado) => {
    expect(mascararValor(entrada)).toBe(esperado);
  });
});

describe('MascaraValorDirective', () => {
  function digitar(texto: string) {
    const fixture = TestBed.createComponent(Hospedeiro);
    fixture.detectChanges();
    const input = fixture.nativeElement.querySelector('input') as HTMLInputElement;
    input.value = texto;
    input.dispatchEvent(new Event('input'));
    return { input, valor: fixture.componentInstance.valor.value };
  }

  it('não mostra letras nem as guarda no formulário', () => {
    expect(digitar('abc')).toMatchObject({ valor: '' });
    expect(digitar('abc').input.value).toBe('');
  });

  it('formata em reais enquanto digita, no campo e no formulário', () => {
    const { input, valor } = digitar('4590');

    expect(input.value).toBe('45,90');
    expect(valor).toBe('45,90');
  });
});
