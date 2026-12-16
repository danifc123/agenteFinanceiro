import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter, map, startWith } from 'rxjs';
import { AuthService } from '../../core/services/auth.service';
import { ThemeService } from '../../core/services/theme.service';
import { IconComponent, NomeIcone } from '../../shared/icon/icon.component';

interface Destino {
  rota: string;
  rotulo: string;
  icone: NomeIcone;
  exato?: boolean;
}

/** Abas principais (celular) e primeiros itens da barra lateral (desktop). */
const ABAS: Destino[] = [
  { rota: '/app', rotulo: 'Início', icone: 'home', exato: true },
  { rota: '/app/despesas', rotulo: 'Despesas', icone: 'despesas' },
  { rota: '/app/receitas', rotulo: 'Receitas', icone: 'receitas' },
  { rota: '/app/projecoes-investimento', rotulo: 'Investir', icone: 'investir' },
];

/** Destinos secundários: ficam na tela "Mais" no celular e na barra lateral no desktop. */
const SECUNDARIOS: Destino[] = [
  { rota: '/app/importar-extrato', rotulo: 'Importar extrato', icone: 'importar' },
  { rota: '/app/planos-investimento', rotulo: 'Planos de investimento', icone: 'planos' },
  { rota: '/app/meta', rotulo: 'Meta de aposentadoria', icone: 'meta' },
  { rota: '/app/chat', rotulo: 'Assistente', icone: 'chat' },
  { rota: '/app/ia', rotulo: 'Assistente de IA', icone: 'ia' },
  { rota: '/app/conta', rotulo: 'Minha conta', icone: 'conta' },
];

@Component({
  selector: 'app-main-layout',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive, IconComponent],
  templateUrl: './main-layout.component.html',
  styleUrl: './main-layout.component.css',
})
export class MainLayoutComponent {
  protected auth = inject(AuthService);
  protected theme = inject(ThemeService);
  private router = inject(Router);

  protected readonly abas = ABAS;
  protected readonly destinosLateral = computed(() => [
    ...ABAS,
    ...SECUNDARIOS,
    ...(this.auth.usuario()?.tipoUsuario === 1
      ? ([{ rota: '/app/usuarios', rotulo: 'Usuários', icone: 'usuarios' }] as Destino[])
      : []),
  ]);

  private readonly url = toSignal(
    this.router.events.pipe(
      filter((e): e is NavigationEnd => e instanceof NavigationEnd),
      map((e) => e.urlAfterRedirects),
      startWith(this.router.url)
    ),
    { initialValue: this.router.url }
  );

  /** "Mais" fica ativa em qualquer tela que não é uma das quatro abas. */
  protected readonly maisAtivo = computed(() => {
    const url = this.url().split('?')[0];
    return !ABAS.some((a) => (a.exato ? url === a.rota : url.startsWith(a.rota)));
  });

  logout(): void {
    this.auth.logout();
  }

  toggleTheme(): void {
    this.theme.toggleTheme();
  }
}
