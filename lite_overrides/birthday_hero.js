/* Lite homepage hero.
 *
 * - Community QR / group number removed.
 * - On a character's birthday: keep the original birthday behaviour, and rotate
 *   the birthday slide(s) together with ONE randomly chosen gallery image
 *   (that image is picked once per page load and stays the same through the loop).
 * - Without a birthday today: show ONE randomly chosen gallery image, static.
 * - Random pool is exactly the 12 Lite gallery images; nothing else.
 * - Gallery slides are not clickable; birthday slides still open the character page.
 */
(() => {
  "use strict";
  const SITE = "";
  const hero = document.getElementById("birthdayHero");
  const media = document.getElementById("heroMedia");
  const caption = document.getElementById("heroCaption");
  const chip = document.getElementById("heroChip");
  const dots = document.getElementById("heroDots");
  const WIKI_VERSION = "1.12.1";
  if (!hero || !media || !caption) return;

  // The 12 deduplicated gallery images (23.png / 23.jpg counted once).
  const GALLERY = [
    "img/hero/01_starry_blue.webp",
    "img/hero/02_white_hair_closeup.webp",
    "img/hero/03_snow_lake_back.webp",
    "img/hero/04_reading_globe.webp",
    "img/hero/05_promenade.webp",
    "img/hero/06_worship.webp",
    "img/hero/07_new_kv.webp",
    "img/hero/08_new_year_2026.webp",
    "img/hero/09_license_celebration.webp",
    "img/hero/10_new_year_2023.webp",
    "img/hero/11_new_year_2024.webp",
    "img/hero/12_new_year_2025.webp",
  ];
  // Pick one image per page load; this same image is used for the whole visit.
  const galleryImage = GALLERY[Math.floor(Math.random() * GALLERY.length)];

  const roster = (window.CODEX || []).filter((c) => !c.hidden);
  const assets = window.CHARACTER_ASSETS || {};
  const esc = (value) => String(value == null ? "" : value).replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
  const params = new URLSearchParams(location.search);
  const forced = params.get("date");
  const now = new Date();
  const today = forced || `${now.getMonth() + 1}月${now.getDate()}日`;
  const todayBirthdays = roster.filter((c) => String(c.birthday || "").trim() === today);

  const birthdayPeople = todayBirthdays;

  function imageCandidates(c) {
    const asset = assets[String(c.id)] || {};
    const skin = (asset.skins || [])[0] || {};
    return [
      `img/bust/${c.id}.webp`,
      skin.bust,
      asset.icon,
      skin.avatar,
      `img/icon/${c.id}.webp`,
    ].filter(Boolean);
  }

  function setImage(candidates, alt) {
    media.innerHTML = "";
    if (!candidates.length) return;
    const img = new Image();
    img.alt = alt || "";
    img.loading = "eager";
    let index = 0;
    img.onerror = () => {
      index += 1;
      if (index < candidates.length) img.src = `${SITE}${candidates[index]}`;
    };
    img.src = `${SITE}${candidates[0]}`;
    img.classList.add("pv-hero-slide-in");
    media.appendChild(img);
  }

  function setGalleryImage() {
    media.innerHTML = "";
    const img = new Image();
    img.alt = "幻想之都的黑猫";
    img.loading = "eager";
    // If the chosen file fails for any reason, fall back to another gallery image.
    const candidates = [galleryImage, ...GALLERY.filter((src) => src !== galleryImage)];
    let index = 0;
    img.onerror = () => {
      index += 1;
      if (index < candidates.length) img.src = `${SITE}${candidates[index]}`;
    };
    img.src = `${SITE}${candidates[0]}`;
    img.classList.add("pv-hero-slide-in");
    media.appendChild(img);
  }

  const slides = [];
  birthdayPeople.forEach((c) => slides.push({ type: "birthday", character: c }));
  // Always append the randomly chosen gallery image: with a birthday it joins
  // the birthday carousel; without a birthday it is the only slide (static).
  slides.push({ type: "gallery" });

  let index = 0;
  let timer = null;

  function renderDots() {
    if (!dots) return;
    dots.hidden = birthdayPeople.length === 0;
    if (birthdayPeople.length === 0) {
      dots.innerHTML = "";
      return;
    }
    dots.innerHTML = slides.map((slide, i) =>
      `<button type="button" class="${i === index ? "on" : ""}" data-slide="${i}" aria-label="切换到第 ${i + 1} 张"></button>`
    ).join("");
  }

  function renderSlide(i) {
    index = (i + slides.length) % slides.length;
    const slide = slides[index];
    if (dots) {
      dots.querySelectorAll("button").forEach((dot) => dot.classList.toggle("on", Number(dot.dataset.slide) === index));
    }
    hero.classList.remove("is-birthday", "is-gallery", "pv-is-linked");
    hero.removeAttribute("data-character-id");
    hero.removeAttribute("role");
    hero.removeAttribute("tabindex");
    hero.style.cursor = "";

    if (slide.type === "gallery") {
      hero.classList.add("is-gallery");
      // Used by CSS for a blurred, full-bleed backdrop behind the contained image.
      hero.style.setProperty("--hero-art", `url("${galleryImage}")`);
      setGalleryImage();
      caption.innerHTML = "";
      caption.hidden = true;
      chip.textContent = `VERSION / ${WIKI_VERSION}`;
      return;
    }

    const c = slide.character;
    hero.style.removeProperty("--hero-art");
    caption.hidden = false;
    hero.classList.add("is-birthday", "pv-is-linked");
    hero.dataset.characterId = String(c.id);
    hero.setAttribute("role", "link");
    hero.setAttribute("tabindex", "0");
    hero.style.cursor = "pointer";
    setImage(imageCandidates(c), c.name);
    caption.innerHTML = `<small>TODAY'S BIRTHDAY</small><b>今日是${esc(c.name)}的生日。</b><span>生日快乐 · 点击查看角色档案 →</span>`;
    chip.textContent = `BIRTHDAY ${todayBirthdays.length > 1 ? `${index + 1}/${todayBirthdays.length}` : ""}`.trim();
  }

  function play() {
    window.clearInterval(timer);
    // Rotate only when there is more than one slide (i.e. a birthday today).
    if (slides.length > 1) timer = window.setInterval(() => renderSlide(index + 1), 5200);
  }

  hero.addEventListener("click", () => {
    const id = hero.getAttribute("data-character-id");
    if (id) location.href = `${SITE}character_detail.html?id=${id}`;
  });
  hero.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    const id = hero.getAttribute("data-character-id");
    if (!id) return;
    event.preventDefault();
    location.href = `${SITE}character_detail.html?id=${id}`;
  });
  if (dots) {
    dots.addEventListener("click", (event) => {
      const dot = event.target.closest("[data-slide]");
      if (!dot) return;
      event.stopPropagation();
      renderSlide(Number(dot.dataset.slide));
      play();
    });
  }
  hero.addEventListener("mouseenter", () => window.clearInterval(timer));
  hero.addEventListener("mouseleave", play);

  renderDots();
  renderSlide(0);
  play();
})();
