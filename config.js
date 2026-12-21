// Configuração da versão de desenvolvimento. Não usa os serviços em produção.
window.PORTUGAL_ROYALE_CONFIG = {
  ws: ['localhost', '127.0.0.1'].includes(location.hostname)
    ? 'ws://' + location.hostname + ':8787'
    : '',
  accountsApi: '',
  googleClientId: '',
  appleClientId: ''
};
