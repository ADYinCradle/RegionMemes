package dev.beatjap.telephone;

import dev.beatjap.content.BeatjapContent;
import net.minecraft.core.BlockPos;
import net.minecraft.core.SectionPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public final class TelephoneBlockEntity extends BlockEntity {
    private TelephoneDirectory.Owner owner;

    public TelephoneBlockEntity(BlockPos pos, BlockState state) {
        super(BeatjapContent.TELEPHONE_ENTITY.get(), pos, state);
    }

    TelephoneDirectory.Owner owner() {
        return owner;
    }

    void setOwner(TelephoneDirectory.Owner owner) {
        this.owner = owner;
        setChanged();
    }

    @Override
    protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        owner = input.read("owner", TelephoneDirectory.Owner.CODEC).orElse(null);
    }

    @Override
    protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        if (owner != null) {
            output.store("owner", TelephoneDirectory.Owner.CODEC, owner);
        }
    }

    @Override
    public void setRemoved() {
        super.setRemoved();
        if (level instanceof ServerLevel serverLevel && getBlockState().getValue(TelephoneBlock.CONNECTED)) {
            BlockPos pos = getBlockPos();
            var chunk = serverLevel.getChunkSource().getChunkNow(SectionPos.blockToSectionCoord(pos.getX()),
                    SectionPos.blockToSectionCoord(pos.getZ()));
            // Commands can skip removal side effects. Chunk unloading leaves the actual block unchanged.
            if (chunk != null && !chunk.getBlockState(pos).is(getBlockState().getBlock())) {
                TelephoneDirectory.get(serverLevel).remove(TelephoneDirectory.address(serverLevel, pos));
            }
        }
    }
}
