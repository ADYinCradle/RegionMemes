package dev.regionalmemes.cooking;

import dev.regionalmemes.RegionalMemes;
import net.minecraft.world.level.ItemLike;
import net.minecraft.world.level.block.CropBlock;

public final class SoyCrop extends CropBlock {
    public SoyCrop(Properties properties) { super(properties); }
    @Override
    protected ItemLike getBaseSeedId() { return RegionalMemes.SOYBEAN.get(); }
}
