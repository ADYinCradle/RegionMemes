package dev.beatjapgun.power;

import dev.beatjapgun.industry.ArsenalWorker;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.schedule.Activity;

/** Loaded industry in one dimension, sampled on the server thread.
 * Generation is actual FE added on the latest machine tick. Storage includes every FE buffer, even damaged ones.
 * Connected machines are intact FE endpoints with a route to another intact endpoint, including idle machines.
 */
public record IndustryMetrics(long generationFePerTick, int connectedMachines, long storedFe, int activeArsenalWorkers) {
    public static IndustryMetrics snapshot(ServerLevel level) {
        int workers = level.getEntities(EntityTypes.VILLAGER, villager -> atWork(level, villager)).size();
        return PowerGrid.metrics(level, workers);
    }

    private static boolean atWork(ServerLevel level, Villager villager) {
        if (!villager.isAlive() || villager.isNoAi() || villager.isTrading()
                || !villager.getVillagerData().profession().is(ArsenalWorker.PROFESSION)
                || !villager.getBrain().isActive(Activity.WORK)) return false;
        var site = villager.getBrain().getMemory(MemoryModuleType.JOB_SITE).orElse(null);
        if (site == null || !site.dimension().equals(level.dimension())) return false;
        var pos = site.pos();
        return pos.closerToCenterThan(villager.position(), 1.73) && PowerGrid.isLoaded(level, pos)
                && level.getPoiManager().existsAtPosition(ArsenalWorker.JOB_SITE, pos)
                && !level.getBlockState(pos).getValue(PoweredMachineBlock.DAMAGED);
    }
}
