package dev.beatjapgun.emplaced;

import java.util.List;
import net.minecraft.resources.Identifier;
import net.minecraft.world.Container;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.neoforged.neoforge.capabilities.BlockCapability;
import org.jspecify.annotations.Nullable;

record CrewSupply(EmplacementCrew crew, BlockEntity crate) {
    static final int RETRY_TICKS = 20;
    private static final Identifier CRATE = Identifier.parse("beatjap:ammo_crate");
    private static final BlockCapability<Container, Player> SUPPLY =
            BlockCapability.create(Identifier.parse("beatjap:crew_supply"), Container.class, Player.class);

    static @Nullable CrewSupply find(Level level, EmplacementCrew crew, EmplacementConfig.Kind kind) {
        int size = kind.size();
        var corner = size == 3 ? crew.anchor().north().west() : crew.anchor();
        var ammo = kind.ammo();
        for (int i = 0; i < size; i++) {
            var row = corner.south(i);
            var column = corner.east(i);
            for (var pos : List.of(row.west(), row.east(size), column.north(), column.south(size))) {
                if (!EmplacementPart.loaded(level, pos)) continue;
                var state = level.getBlockState(pos);
                if (!state.typeHolder().is(CRATE)) continue;
                var crate = level.getBlockEntity(pos);
                var stock = level.getCapability(SUPPLY, pos, state, crate, crew.owner());
                if (stock != null && stock.hasAnyMatching(stack -> stack.is(ammo))) return new CrewSupply(crew, crate);
            }
        }
        return null;
    }

    boolean present(Level level) {
        return !crate.isRemoved() && EmplacementPart.loaded(level, crate.getBlockPos());
    }

    @Nullable Container stock(Level level) {
        return level.getCapability(SUPPLY, crate.getBlockPos(), crew.owner());
    }
}
