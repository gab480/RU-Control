// Table Full Width Handler
// Ativa w-full nas tabelas quando viewport >= 1732x952

(function() {
  'use strict';

  // Configuração do breakpoint personalizado
  const BREAKPOINT_WIDTH = 1732;
  const BREAKPOINT_HEIGHT = 952;

  // Seletores dos containers de tabela por template
  const TABLE_CONTAINERS = [
    // Gestão - lunch.html e dinner.html
    '.gestao-table-container',
    // Alunos - menu_lunch.html e menu_dinner.html
    '.alunos-table-container'
  ];

  let isActive = false;
  let mediaQueryList = null;

  // Verifica se o viewport atende aos critérios
  function checkViewport() {
    return window.innerWidth >= BREAKPOINT_WIDTH && window.innerHeight >= BREAKPOINT_HEIGHT;
  }

  // Aplica/remover classe w-full nos containers
  function toggleFullWidth(force) {
    const shouldActivate = force !== undefined ? force : checkViewport();

    if (shouldActivate === isActive) return; // Sem mudança necessária

    TABLE_CONTAINERS.forEach(selector => {
      document.querySelectorAll(selector).forEach(container => {
        if (shouldActivate) {
          // Remove max-width constraints e força w-full
          container.classList.add('table-full-width-active');
          container.style.maxWidth = 'none';
          container.style.width = '100%';
        } else {
          // Restaura estilos originais
          container.classList.remove('table-full-width-active');
          container.style.maxWidth = '';
          container.style.width = '';
        }
      });
    });

    isActive = shouldActivate;
    console.log(`[TableFullWidth] ${isActive ? 'Ativado' : 'Desativado'} - Viewport: ${window.innerWidth}x${window.innerHeight}`);
  }

  // Inicializa MediaQueryListener para performance
  function initMediaQueryListener() {
    const mediaQuery = `(min-width: ${BREAKPOINT_WIDTH}px) and (min-height: ${BREAKPOINT_HEIGHT}px)`;
    mediaQueryList = window.matchMedia(mediaQuery);

    const handler = (e) => toggleFullWidth(e.matches);

    // Verificação inicial
    toggleFullWidth(mediaQueryList.matches);

    // Listener para mudanças
    if (mediaQueryList.addEventListener) {
      mediaQueryList.addEventListener('change', handler);
    } else {
      // Fallback para navegadores antigos
      mediaQueryList.addListener(handler);
    }
  }

  // Fallback com ResizeObserver para casos edge
  function initResizeObserver() {
    const observer = new ResizeObserver(() => {
      if (!mediaQueryList) return;
      // Só verifica se não estamos no estado correto
      const matches = checkViewport();
      if (matches !== isActive) {
        toggleFullWidth(matches);
      }
    });

    observer.observe(document.body);
  }

  // Expõe API pública para uso manual se necessário
  window.TableFullWidth = {
    activate: () => toggleFullWidth(true),
    deactivate: () => toggleFullWidth(false),
    toggle: () => toggleFullWidth(),
    isActive: () => isActive,
    breakpoints: { width: BREAKPOINT_WIDTH, height: BREAKPOINT_HEIGHT }
  };

  // Inicialização quando DOM pronto
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  function init() {
    initMediaQueryListener();
    initResizeObserver();
  }
})();