/* DazzyCoffee – JavaScript nhỏ thay cho state của React (menu, giỏ hàng, slider, loader). */
(function () {
  var $ = function (id) { return document.getElementById(id); };

  // Loader: chỉ hiện ở lần mở trang đầu tiên trong phiên (giống React hiển thị lúc tải app)
  var loader = $('page-loader');
  if (loader) {
    var seen = false;
    try { seen = sessionStorage.getItem('dz_loaded') === '1'; sessionStorage.setItem('dz_loaded', '1'); } catch (e) {}
    if (seen) { loader.remove(); }
    else {
      window.addEventListener('load', function () {
        setTimeout(function () {
          loader.style.transition = 'opacity .4s'; loader.style.opacity = '0';
          setTimeout(function () { loader.remove(); }, 400);
        }, 900);
      });
    }
  }

  // Header đổi nền khi cuộn
  var header = $('site-header');
  var onScroll = function () { if (header) header.classList.toggle('scrolled', window.scrollY > 50); };
  window.addEventListener('scroll', onScroll); onScroll();

  // Menu mobile
  var nav = $('main-nav'), burger = $('hamburger'), overlay = $('mobile-overlay');
  var setMenu = function (open) {
    if (!nav) return;
    nav.classList.toggle('active', open);
    if (burger) burger.classList.toggle('active', open);
    if (overlay) overlay.style.display = open ? 'block' : 'none';
    document.body.style.overflow = open ? 'hidden' : '';
  };
  if ($('mobile-toggle')) $('mobile-toggle').addEventListener('click', function () { setMenu(!nav.classList.contains('active')); });
  if (overlay) overlay.addEventListener('click', function () { setMenu(false); });
  if (nav) nav.querySelectorAll('.nav-link').forEach(function (a) { a.addEventListener('click', function () { setMenu(false); }); });

  // Menu hồ sơ
  var pToggle = $('profile-toggle'), pMenu = $('profile-menu');
  if (pToggle && pMenu) {
    pToggle.addEventListener('click', function (e) { e.stopPropagation(); pMenu.hidden = !pMenu.hidden; });
    document.addEventListener('click', function (e) { if (!$('profile-wrap').contains(e.target)) pMenu.hidden = true; });
  }

  // Giỏ hàng trượt bên phải
  var cartOverlay = $('cart-overlay');
  var setCart = function (open) {
    if (!cartOverlay) return;
    cartOverlay.hidden = !open;
    if (!open && location.search.indexOf('cart=open') !== -1) {
      var url = new URL(location.href); url.searchParams.delete('cart');
      history.replaceState(null, '', url.toString());
    }
  };
  if ($('cart-toggle')) $('cart-toggle').addEventListener('click', function () { setCart(true); });
  if ($('cart-close')) $('cart-close').addEventListener('click', function () { setCart(false); });
  if (cartOverlay) cartOverlay.addEventListener('click', function (e) { if (e.target === cartOverlay) setCart(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { setCart(false); setMenu(false); } });

  // Slider sản phẩm 4 món/trang
  document.querySelectorAll('[data-slider]').forEach(function (box) {
    var slides = box.querySelectorAll('[data-slide]'), i = 0;
    var show = function (n) { i = (n + slides.length) % slides.length; slides.forEach(function (s, k) { s.hidden = k !== i; }); };
    var prev = box.querySelector('[data-prev]'), next = box.querySelector('[data-next]');
    if (prev) prev.addEventListener('click', function () { show(i - 1); });
    if (next) next.addEventListener('click', function () { show(i + 1); });
  });

  // Hiện/ẩn mật khẩu
  document.querySelectorAll('[data-toggle-password]').forEach(function (icon) {
    icon.addEventListener('click', function () {
      var input = $(icon.getAttribute('data-toggle-password'));
      input.type = input.type === 'password' ? 'text' : 'password';
      icon.textContent = input.type === 'password' ? '👀' : '🙈';
    });
  });

  // Thông báo tự ẩn sau 5 giây
  document.querySelectorAll('.flash').forEach(function (f) {
    setTimeout(function () { f.style.transition = 'opacity .5s'; f.style.opacity = '0'; setTimeout(function () { f.remove(); }, 500); }, 5000);
  });
})();
