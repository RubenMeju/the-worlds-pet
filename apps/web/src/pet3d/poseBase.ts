import type { Object3D } from "three";

interface PoseRecord {
  quaternion: [number, number, number, number];
  position: [number, number, number];
  scale: [number, number, number];
}

/**
 * Capa de pose base para capas aditivas (look-at, muelles, etc.).
 *
 * Three.js `PropertyMixer.apply` compara la mezcla de este frame con la del
 * anterior y, si es idéntica (p. ej. un canal constante o en STEP), NO vuelve
 * a escribir la propiedad del objeto. Si una capa aditiva muta directamente
 * `bone.quaternion`, el delta se acumula frame a frame sobre la pose anterior
 * y el hueso termina girando sin control.
 *
 * Solución: antes de `mixer.update()` se restaura la última pose base conocida
 * de cada hueso; el mixer escribe solo lo que cambia y lo que no cambia ya es
 * correcto (la base restaurada); después se captura esa base limpia y las capas
 * aditivas se aplican sobre ella. El siguiente frame la base se restaura de
 * nuevo, así que ningún delta se acumula jamás.
 */
export class BasePoseLayer {
  private readonly records = new Map<Object3D, PoseRecord>();

  register(objects: Iterable<Object3D>): void {
    for (const obj of objects) {
      const q = obj.quaternion;
      const p = obj.position;
      const s = obj.scale;
      this.records.set(obj, {
        quaternion: [q.x, q.y, q.z, q.w],
        position: [p.x, p.y, p.z],
        scale: [s.x, s.y, s.z],
      });
    }
  }

  /** Devuelve los huesos a la última pose base capturada (sin deltas aditivos). */
  restore(): void {
    for (const [obj, rec] of this.records) {
      obj.quaternion.set(rec.quaternion[0], rec.quaternion[1], rec.quaternion[2], rec.quaternion[3]);
      obj.position.set(rec.position[0], rec.position[1], rec.position[2]);
      obj.scale.set(rec.scale[0], rec.scale[1], rec.scale[2]);
    }
  }

  /** Captura la pose base limpia que acaba de producir el mixer. */
  capture(): void {
    for (const [obj, rec] of this.records) {
      const q = obj.quaternion;
      const p = obj.position;
      const s = obj.scale;
      rec.quaternion[0] = q.x;
      rec.quaternion[1] = q.y;
      rec.quaternion[2] = q.z;
      rec.quaternion[3] = q.w;
      rec.position[0] = p.x;
      rec.position[1] = p.y;
      rec.position[2] = p.z;
      rec.scale[0] = s.x;
      rec.scale[1] = s.y;
      rec.scale[2] = s.z;
    }
  }

  get size(): number {
    return this.records.size;
  }
}
