import { Routes } from '@angular/router';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { AuthService } from './core/services/auth.service';
import { MainLayoutComponent } from './layout/main-layout/main-layout.component';
import { HomeComponent } from './features/home/home.component';
import { ReceitasListComponent } from './features/receitas/receitas-list.component';
import { DespesasListComponent } from './features/despesas/despesas-list.component';
import { UsuariosListComponent } from './features/usuarios/usuarios-list.component';
import { ConectarBancoComponent } from './features/conectar-banco/conectar-banco.component';
import { InvestimentosComponent } from './features/investimentos/investimentos.component';
import { PlanosInvestimentoComponent } from './features/planos-investimento/planos-investimento.component';
import { ExcluirContaComponent } from './features/conta/excluir-conta.component';
import { MaisComponent } from './features/mais/mais.component';

function authGuard() {
  const auth = inject(AuthService);
  const router = inject(Router);
  if (auth.isAuthenticated()) return true;
  return router.createUrlTree(['/login']);
}

function rootGuard() {
  const auth = inject(AuthService);
  const router = inject(Router);
  if (auth.usuario()?.tipoUsuario === 1) return true;
  return router.createUrlTree(['/app']);
}

export const routes: Routes = [
  { path: 'login', loadComponent: () => import('./features/login/login.component').then(m => m.LoginComponent) },
  { path: 'registro', loadComponent: () => import('./features/registro/registro.component').then(m => m.RegistroComponent) },
  { path: 'esqueci-senha', loadComponent: () => import('./features/esqueci-senha/esqueci-senha.component').then(m => m.EsqueciSenhaComponent) },
  {
    path: 'app',
    canActivate: [authGuard],
    component: MainLayoutComponent,
    children: [
      { path: '', pathMatch: 'full', component: HomeComponent },
      { path: 'receitas', component: ReceitasListComponent },
      { path: 'despesas', component: DespesasListComponent },
      { path: 'projecoes-investimento', component: InvestimentosComponent },
      { path: 'planos-investimento', component: PlanosInvestimentoComponent },
      { path: 'usuarios', component: UsuariosListComponent },
      { path: 'mais', component: MaisComponent },
      { path: 'conta', component: ExcluirContaComponent },
      { path: 'ia', loadComponent: () => import('./features/ia/provedor-ia.component').then(m => m.ProvedorIAComponent) },
      { path: 'chat', loadComponent: () => import('./features/chat/chat.component').then(m => m.ChatComponent) },
      { path: 'meta', loadComponent: () => import('./features/meta/meta-aposentadoria.component').then(m => m.MetaAposentadoriaComponent) },
      { path: 'importar-extrato', loadComponent: () => import('./features/importar-extrato/importar-extrato.component').then(m => m.ImportarExtratoComponent) },
      { path: 'conectar-banco', component: ConectarBancoComponent, canActivate: [rootGuard] },
    ],
  },
  { path: '', redirectTo: 'app', pathMatch: 'full' },
  { path: '**', redirectTo: 'app' },
];
