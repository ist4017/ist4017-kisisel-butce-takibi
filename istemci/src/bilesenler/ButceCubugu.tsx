import { dolulukSinifi } from '../yardimci.ts';

// Dış kutu gridir; iç kutunun genişliği ve rengi yüzdeye bağlıdır.
export function ButceCubugu({ yuzde }: { yuzde: number }) {
  return (
    <div className="progress-track" role="img" aria-label={`Bütçe doluluğu: yüzde ${yuzde}`}>
      <div
        className={`progress-fill ${dolulukSinifi(yuzde)}`}
        style={{ width: `${Math.min(yuzde, 100)}%` }}
      />
    </div>
  );
}
