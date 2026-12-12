package dev.beatjapgun.power;

import dev.beatjapgun.industry.ArsenalWorker;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityTypes;

/** Loaded industry in one dimension, sampled on the server thread.
 * Generation is actual FE added on the latest machine tick. Storage includes every FE buffer, even damaged ones.
 * Connected machines are intact FE endpoints with a route to another intact endpoint, including idle machines.
 */
public record IndustryMetrics(long generationFePerTick, int connectedMachines, long storedFe, int activeArsenalWorkers) {
    public static IndustryMetrics snapshot(ServerLevel level) {
        int workers = level.getEntities(EntityTypes.VILLAGER, v -> ArsenalWorker.activeSite(level, v) != null).size();
        return PowerGrid.metrics(level, workers);
    }
}
