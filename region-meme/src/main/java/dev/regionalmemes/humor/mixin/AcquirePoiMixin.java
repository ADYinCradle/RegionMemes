package dev.regionalmemes.humor.mixin;

import com.mojang.datafixers.util.Pair;
import dev.regionalmemes.humor.MemeEvents;
import it.unimi.dsi.fastutil.longs.Long2ObjectMap;
import java.util.Optional;
import java.util.function.BiPredicate;
import java.util.function.Predicate;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.behavior.AcquirePoi;
import net.minecraft.world.entity.ai.behavior.declarative.MemoryAccessor;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiType;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import org.apache.commons.lang3.mutable.MutableLong;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(AcquirePoi.class)
abstract class AcquirePoiMixin {
    @Redirect(method = "lambda$create$3", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/ai/village/poi/PoiManager;findAllClosestFirstWithType(Ljava/util/function/Predicate;Ljava/util/function/Predicate;Lnet/minecraft/core/BlockPos;ILnet/minecraft/world/entity/ai/village/poi/PoiManager$Occupancy;)Ljava/util/stream/Stream;"))
    private static Stream<Pair<Holder<PoiType>, BlockPos>> regionalMemes$jobSites(PoiManager manager,
            Predicate<Holder<PoiType>> types, Predicate<BlockPos> positions, BlockPos center, int range,
            PoiManager.Occupancy occupancy, boolean adultsOnly, MutableLong nextScan, Long2ObjectMap<?> retries,
            Predicate<?> poiFilter, BiPredicate<?, ?> locationFilter, MemoryAccessor<?, ?> memory,
            Optional<Byte> event, ServerLevel level, PathfinderMob mob, long time) {
        var candidates = manager.findAllClosestFirstWithType(types, positions, center, range, occupancy);
        if (!(mob instanceof Villager villager)) return candidates;
        return candidates.filter(candidate -> !VillagerProfession.ALL_ACQUIRABLE_JOBS.test(candidate.getFirst())
                || MemeEvents.allowsJobSite(level, villager, candidate.getSecond()));
    }
}
