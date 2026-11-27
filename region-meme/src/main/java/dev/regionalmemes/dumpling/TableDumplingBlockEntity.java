package dev.regionalmemes.dumpling;

import dev.regionalmemes.RegionalMemes;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponentGetter;
import net.minecraft.core.component.DataComponentMap;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public final class TableDumplingBlockEntity extends BlockEntity {
    private static final String FILLING_TAG = "filling";

    private ItemStack filling = ItemStack.EMPTY;

    public TableDumplingBlockEntity(BlockPos pos, BlockState state) {
        super(RegionalMemes.TABLE_DUMPLING_BLOCK_ENTITY.get(), pos, state);
    }

    public ItemStack getFilling() {
        return filling.copy();
    }

    ItemContainerContents fillingContents() {
        return filling.isEmpty() ? ItemContainerContents.EMPTY : ItemContainerContents.fromItems(List.of(filling));
    }

    @Override
    protected void applyImplicitComponents(DataComponentGetter components) {
        super.applyImplicitComponents(components);
        filling = components.getOrDefault(DataComponents.CONTAINER, ItemContainerContents.EMPTY).copyOne().copyWithCount(1);
    }

    @Override
    protected void collectImplicitComponents(DataComponentMap.Builder components) {
        super.collectImplicitComponents(components);
        components.set(DataComponents.CONTAINER, fillingContents());
    }

    @Override
    protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        filling = input.read(FILLING_TAG, ItemStack.CODEC).orElse(ItemStack.EMPTY).copyWithCount(1);
    }

    @Override
    protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        if (!filling.isEmpty()) {
            output.store(FILLING_TAG, ItemStack.CODEC, filling);
        }
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        return saveWithoutMetadata(registries);
    }

    @Override
    public ClientboundBlockEntityDataPacket getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }
}
