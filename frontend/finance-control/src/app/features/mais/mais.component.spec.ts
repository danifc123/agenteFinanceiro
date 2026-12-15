import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { MaisComponent } from './mais.component';

describe('MaisComponent', () => {
  function montar(): HTMLElement {
    TestBed.configureTestingModule({
      imports: [MaisComponent],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    const fixture = TestBed.createComponent(MaisComponent);
    fixture.detectChanges();
    return fixture.nativeElement as HTMLElement;
  }

  it('oferece a meta de aposentadoria, o chat e a configuração de IA', () => {
    const el = montar();

    const rotas = Array.from(el.querySelectorAll('a.linha')).map((a) => a.getAttribute('href'));

    expect(rotas).toContain('/app/meta');
    expect(rotas).toContain('/app/chat');
    expect(rotas).toContain('/app/ia');
  });
});
