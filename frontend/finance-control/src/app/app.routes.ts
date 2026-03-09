import { Routes } from '@angular/router';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { AuthService } from './core/services/auth.service';

function authGuard() {
  const auth = inject(AuthService);
  const router = inject(Router);
  if (auth.isAuthenticated()) return true;
  return router.createUrlTree(['/login']);
}

export const routes: Routes = [
  { path: 'login', loadComponent: () => import('./features/login/login.component').then(m => m.LoginComponent) },
  { path: 'registro', loadComponent: () => import('./features/registro/registro.component').then(m => m.RegistroComponent) },
  { path: 'esqueci-senha', loadComponent: () => import('./features/esqueci-senha/esqueci-senha.component').then(m => m.EsqueciSenhaComponent) },
  { path: '', loadComponent: () => import('./features/home/home.component').then(m => m.HomeComponent), canActivate: [authGuard] },
  { path: '**', redirectTo: '' },
];
