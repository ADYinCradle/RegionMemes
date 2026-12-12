package dev.beatjapgun.power.generator;

import dev.beatjapgun.power.PoweredMachineBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.SectionPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import org.jspecify.annotations.Nullable;

public abstract class GeneratorBlockEntity extends PoweredMachineBlockEntity implements MenuProvider {
    public static final int CAPACITY = 8000;
    public final GeneratorKind kind;

    GeneratorBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state, EnergyRole.SOURCE, CAPACITY, 0, ((GeneratorBlock) state.getBlock()).kind.output);
        kind = ((GeneratorBlock) state.getBlock()).kind;
    }

    static @Nullable LevelChunk loadedChunk(Level level, BlockPos pos) {
        return level.getChunkSource().getChunkNow(SectionPos.blockToSectionCoord(pos.getX()),
                SectionPos.blockToSectionCoord(pos.getZ()));
    }

    @Override protected boolean allowsEnergyOutput(ServerLevel level) { return !level.hasNeighborSignal(worldPosition); }

    abstract int comparatorSignal();

    @Override public Component getDisplayName() { return getBlockState().getBlock().getName(); }

    @Override public GeneratorMenu createMenu(int id, Inventory inventory, Player player) {
        return new GeneratorMenu(id, inventory, this);
    }

    @Override public void writeClientSideData(AbstractContainerMenu menu, RegistryFriendlyByteBuf buffer) {
        buffer.writeEnum(kind);
    }
}
