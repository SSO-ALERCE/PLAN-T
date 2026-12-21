export function Disclaimer() {
  return (
    <div role="note" className="border-b border-line bg-surface/60 px-4 py-2 text-sm text-gray-300">
      <strong className="text-gray-100">Herramienta experimental.</strong> No es un sistema oficial y no reemplaza a la{" "}
      <a className="underline" href="https://www.meteochile.gob.cl" target="_blank" rel="noopener noreferrer">
        Dirección Meteorológica de Chile
      </a>{" "}
      ni al{" "}
      <a className="underline" href="https://www.senapred.cl/alertas/" target="_blank" rel="noopener noreferrer">
        SENAPRED (alertas oficiales)
      </a>
      . El índice es una categoría de vigilancia, no una probabilidad.
    </div>
  );
}
