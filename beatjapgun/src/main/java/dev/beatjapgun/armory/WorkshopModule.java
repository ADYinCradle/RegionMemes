package dev.beatjapgun.armory;

import com.mojang.serialization.Codec;
import java.util.Locale;
import net.minecraft.network.chat.Component;
import net.minecraft.util.StringRepresentable;

public enum WorkshopModule implements StringRepresentable {
    BUDDY_PORTRAIT, EXTENDED_MAGAZINE, SCOPE, CALIBRATION_SCREW, QUICK_RELEASE;

    public static final Codec<WorkshopModule> CODEC = StringRepresentable.fromEnum(WorkshopModule::values);
    @Override
    public String getSerializedName() { return name().toLowerCase(Locale.ROOT); }
    public Component title() { return Component.translatable("item.beatjapgun." + getSerializedName()); }
    public Component description() { return Component.translatable("module.beatjapgun." + getSerializedName()); }
}
