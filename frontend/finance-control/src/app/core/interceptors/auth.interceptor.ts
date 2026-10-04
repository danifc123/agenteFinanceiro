import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';
import { AuthService } from '../services/auth.service';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(AuthService);
  const token = auth.getToken();
  if (token) {
    req = req.clone({
      setHeaders: { Authorization: `Bearer ${token}` },
    });
  }

  return next(req).pipe(
    catchError((erro: HttpErrorResponse) => {
      // 401 numa requisição que já levava token: a sessão expirou (não é senha errada no
      // login, que é um 401 sem token). Desloga e manda pro login em vez de deixar as telas
      // vazias sem explicação.
      if (erro.status === 401 && token) {
        auth.logout('expirada');
      }
      return throwError(() => erro);
    })
  );
};
