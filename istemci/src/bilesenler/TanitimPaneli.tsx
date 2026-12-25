// Giriş ve kayıt sayfalarının yanında duran kısa tanıtım.
export function TanitimPaneli() {
  return (
    <aside className="auth-aside">
      <p>Her harcamaya bir çizgi.</p>
      <ul>
        <li>Kayıtlarını yalnız sen görürsün, yönetici bile göremez.</li>
        <li>Kira gibi aylık giderler kendiliğinden yazılır.</li>
        <li>İşlemlerini CSV olarak alabilir, hesabını tamamen silebilirsin.</li>
      </ul>
    </aside>
  );
}
