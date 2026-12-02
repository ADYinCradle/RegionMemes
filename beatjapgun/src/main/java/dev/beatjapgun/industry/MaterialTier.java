package dev.beatjapgun.industry;

import com.mojang.serialization.Codec;
import dev.beatjapgun.armory.Armory;
import java.util.Locale;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.item.ItemStack;

public enum MaterialTier implements StringRepresentable {
    FACTORY, GOLD, DIAMOND, NETHERITE, STAR, COMPRESSED_GOLD;

    public static final Codec<MaterialTier> CODEC = StringRepresentable.fromEnum(MaterialTier::values);

    @Override
    public String getSerializedName() { return name().toLowerCase(Locale.ROOT); }

    public static MaterialTier of(ItemStack stack) { return stack.getOrDefault(Armory.MATERIAL_TIER.get(), FACTORY); }
}
