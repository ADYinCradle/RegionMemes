package dev.beatjapgun.emplaced;

import com.mojang.datafixers.util.Pair;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Optional;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.neoforged.neoforge.attachment.AttachmentType;
import org.jspecify.annotations.Nullable;

/** Only the anchor holds reserves. A fallen member leaves a claim until a player takes over or the attack retreats. */
public record BattleStock(Optional<Claim> claim, ItemContainerContents reserve) {
    public record Claim(UUID battle, UUID member, boolean occupied) {
        static final Codec<Claim> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                UUIDUtil.CODEC.fieldOf("battle").forGetter(Claim::battle),
                UUIDUtil.CODEC.fieldOf("member").forGetter(Claim::member),
                Codec.BOOL.fieldOf("occupied").forGetter(Claim::occupied)
        ).apply(instance, Claim::new));
    }

    private static final BattleStock EMPTY = new BattleStock(Optional.empty(), ItemContainerContents.EMPTY);
    private static final MapCodec<BattleStock> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Claim.CODEC.optionalFieldOf("claim").forGetter(BattleStock::claim),
            ItemContainerContents.CODEC.fieldOf("reserve").forGetter(BattleStock::reserve)
    ).apply(instance, BattleStock::new));
    public static final AttachmentType<BattleStock> TYPE = AttachmentType.builder(() -> EMPTY).serialize(CODEC).build();

    public static BattleStock of(EmplacementBlockEntity station) {
        var stock = station.getExistingDataOrNull(TYPE);
        return stock == null ? EMPTY : stock;
    }

    public boolean occupied() { return claim.isPresent() && claim.get().occupied; }

    static void bind(EmplacementBlockEntity station, UUID battle, UUID member, ItemContainerContents reserve) {
        station.setData(TYPE, new BattleStock(Optional.of(new Claim(battle, member, true)), reserve));
    }

    public static @Nullable Pair<BlockPos, Runnable> order(EmplacementBlockEntity station, UUID battle, Mob soldier) {
        var claim = of(station).claim.orElse(null);
        if (claim == null || !claim.occupied || !claim.battle.equals(battle) || !claim.member.equals(soldier.getUUID()))
            return null;
        return EmplacementCrew.battleOrder(station, soldier);
    }

    public static void exit(EmplacementBlockEntity station, UUID battle, UUID member, boolean withdraw) {
        var stock = of(station);
        var claim = stock.claim.orElse(null);
        if (claim == null || !claim.battle.equals(battle) || !claim.member.equals(member)) return;
        var guard = station.crew(EmplacementCrew.Role.OPERATOR);
        if (guard != null) guard.release();
        if (withdraw) {
            var level = (ServerLevel) station.getLevel();
            var anchor = station.getBlockPos();
            EmplacementPart.clear(level, anchor, station.kind);
            level.setBlock(anchor, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_SKIP_ALL_SIDEEFFECTS);
        } else {
            station.setData(TYPE, new BattleStock(Optional.of(new Claim(battle, member, false)), stock.reserve));
        }
    }

    static void capture(EmplacementBlockEntity station) {
        var stock = of(station);
        if (stock.claim.isPresent()) station.setData(TYPE, new BattleStock(Optional.empty(), stock.reserve));
    }

    static @Nullable ItemContainerContents removeForPacking(EmplacementBlockEntity station) {
        var stock = station.hasData(TYPE) ? station.removeData(TYPE) : null;
        if (station.getLevel().removeBlock(station.getBlockPos(), false))
            return stock == null ? ItemContainerContents.EMPTY : stock.reserve;
        if (stock != null) station.setData(TYPE, stock);
        return null;
    }

    static void drop(ServerLevel level, EmplacementBlockEntity station) {
        if (station.hasData(TYPE)) station.removeData(TYPE).reserve.itemCopies()
                .forEach(stack -> Block.popResource(level, station.getBlockPos(), stack));
    }
}
