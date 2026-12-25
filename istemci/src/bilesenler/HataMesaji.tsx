export function HataMesaji({ mesaj }: { mesaj: string }) {
  return (
    <div className="notice notice-error" role="alert">
      {mesaj}
    </div>
  );
}
