import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { MainLayoutComponent } from './main-layout.component';

describe('MainLayoutComponent', () => {
  it('a barra lateral inclui a meta de aposentadoria, o chat e a configuração de IA', () => {
    TestBed.configureTestingModule({
      imports: [MainLayoutComponent],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    const fixture = TestBed.createComponent(MainLayoutComponent);
    fixture.detectChanges();

    const rotas = Array.from(
      (fixture.nativeElement as HTMLElement).querySelectorAll('.sidebar-nav a')
    ).map((a) => a.getAttribute('href'));

    expect(rotas).toContain('/app/meta');
    expect(rotas).toContain('/app/chat');
    expect(rotas).toContain('/app/ia');
  });
});
