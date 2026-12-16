import { Component, computed, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../core/services/auth.service';
import { ThemeService } from '../../core/services/theme.service';
import { IconComponent, NomeIcone } from '../../shared/icon/icon.component';

interface Item {
  rota: string;
  rotulo: string;
  detalhe: string;
  icone: NomeIcone;
}

interface Grupo {
  titulo: string;
  itens: Item[];
}

/** Destinos secundários do app no celular (a barra de abas só comporta os principais). */
@Component({
  selector: 'app-mais',
  standalone: true,
  imports: [RouterLink, IconComponent],
  templateUrl: './mais.component.html',
  styleUrl: './mais.component.css',
})
export class MaisComponent {
  protected auth = inject(AuthService);
  protected theme = inject(ThemeService);

  private readonly root = computed(() => this.auth.usuario()?.tipoUsuario === 1);

  protected readonly grupos = computed<Grupo[]>(() => {
    const conta: Item[] = [
      { rota: '/app/conta', rotulo: 'Minha conta', detalhe: 'Dados e exclusão da conta', icone: 'conta' },
    ];
    if (this.root()) {
      conta.push(
        { rota: '/app/usuarios', rotulo: 'Usuários', detalhe: 'Todos os cadastros', icone: 'usuarios' },
        { rota: '/app/conectar-banco', rotulo: 'Conectar banco', detalhe: 'Open Finance, em breve', icone: 'banco' }
      );
    }
    return [
      {
        titulo: 'Lançamentos',
        itens: [
          { rota: '/app/importar-extrato', rotulo: 'Importar extrato', detalhe: 'PDF do banco ou do cartão', icone: 'importar' },
        ],
      },
      {
        titulo: 'Inteligência',
        itens: [
          { rota: '/app/chat', rotulo: 'Assistente', detalhe: 'Pergunte sobre o seu dinheiro', icone: 'chat' },
          { rota: '/app/ia', rotulo: 'Assistente de IA', detalhe: 'Provedor e chave de API', icone: 'ia' },
        ],
      },
      {
        titulo: 'Investimentos',
        itens: [
          { rota: '/app/planos-investimento', rotulo: 'Planos de investimento', detalhe: 'Seus planos salvos', icone: 'planos' },
          { rota: '/app/meta', rotulo: 'Meta de aposentadoria', detalhe: 'Idade e renda desejadas', icone: 'meta' },
        ],
      },
      { titulo: 'Conta', itens: conta },
    ];
  });

  toggleTheme(): void {
    this.theme.toggleTheme();
  }

  logout(): void {
    this.auth.logout();
  }
}
