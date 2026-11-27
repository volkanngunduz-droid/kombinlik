---
title: İletişim
slug: iletisim
description: Kombinlik ile iletişime geç. Öneri, düzeltme ve işbirliği taleplerini formdan iletebilirsin.
---

Öneri, düzeltme ya da işbirliği talebin için aşağıdaki formu doldurabilirsin. Mesajına en kısa sürede dönmeye çalışırız.

<form name="iletisim" method="POST" action="/tesekkurler/" data-netlify="true" netlify-honeypot="bot-field" class="contact">
<input type="hidden" name="form-name" value="iletisim">
<p hidden><label>Bu alanı doldurma: <input name="bot-field"></label></p>
<label>Adın<input type="text" name="ad" required></label>
<label>E-posta adresin<input type="email" name="eposta" required></label>
<label>Konu<input type="text" name="konu"></label>
<label>Mesajın<textarea name="mesaj" rows="6" required></textarea></label>
<button type="submit">Gönder</button>
</form>

Formu göndererek [Gizlilik Politikası](/gizlilik-politikasi/) kapsamında bilgilerinin mesajına yanıt vermek amacıyla işlenmesini kabul etmiş olursun.
