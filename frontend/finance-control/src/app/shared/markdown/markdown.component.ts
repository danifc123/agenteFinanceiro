import { NgTemplateOutlet } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { analisarMarkdown } from './markdown';

/**
 * Exibe texto em markdown (respostas do assistente). A árvore vem de `analisarMarkdown` e é
 * desenhada só com elementos e interpolação do Angular: nenhum `innerHTML`, então o texto da IA
 * nunca vira HTML.
 */
@Component({
  selector: 'app-markdown',
  standalone: true,
  imports: [NgTemplateOutlet],
  templateUrl: './markdown.component.html',
  styleUrl: './markdown.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MarkdownComponent {
  readonly texto = input.required<string>();

  protected readonly blocos = computed(() => analisarMarkdown(this.texto()));
}
