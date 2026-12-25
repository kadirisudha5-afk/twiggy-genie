import { useEffect, useState } from "react";
import { getFallbackFoodImage } from "../../utils/foodImages";

interface FoodImageProps {
  src?: string | null;
  alt: string;
  category?: string | null;
  cuisine?: string | null;
  className?: string;
  loading?: "lazy" | "eager";
}

export function FoodImage({
  src,
  alt,
  category,
  cuisine,
  className = "h-full w-full object-cover",
  loading = "lazy",
}: FoodImageProps) {
  const fallback = getFallbackFoodImage(alt, category, cuisine);
  const [currentSrc, setCurrentSrc] = useState<string>(src && src.trim() ? src : fallback);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    const next = src && src.trim() ? src : fallback;
    setCurrentSrc(next);
    setLoaded(false);
  }, [src, fallback]);

  return (
    <div className="relative h-full w-full overflow-hidden bg-stone-100">
      {!loaded && (
        <div
          aria-hidden="true"
          className="absolute inset-0 animate-pulse bg-gradient-to-br from-stone-200 via-stone-100 to-orange-50"
        />
      )}
      <img
        src={currentSrc}
        alt={alt}
        loading={loading}
        decoding="async"
        onLoad={() => setLoaded(true)}
        onError={() => {
          setLoaded(true);
          if (currentSrc !== fallback) {
            setCurrentSrc(fallback);
          }
        }}
        className={`${className} transition-opacity duration-300 ${loaded ? "opacity-100" : "opacity-0"}`}
      />
    </div>
  );
}
