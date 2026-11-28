package dev.beatjapgun.armory;

import com.mojang.serialization.Codec;
import java.util.Locale;
import net.minecraft.network.chat.Component;
import net.minecraft.util.StringRepresentable;

public enum WorkshopModule implements StringRepresentable {
    EXTENDED_MAGAZINE(Socket.MAGAZINE), EMBER_RUNE(Socket.AMMUNITION),
    VENOM_RUNE(Socket.AMMUNITION), SCOPE(Socket.OPTIC), ECHO_SEAL(Socket.CHARM);

    public enum Socket {
        MAGAZINE, AMMUNITION, OPTIC, CHARM;
        public Component title() {
            return Component.translatable("socket.beatjapgun." + name().toLowerCase(Locale.ROOT));
        }
    }

    public static final Codec<WorkshopModule> CODEC = StringRepresentable.fromEnum(WorkshopModule::values);
    public final Socket socket;
    WorkshopModule(Socket socket) { this.socket = socket; }
    @Override
    public String getSerializedName() { return name().toLowerCase(Locale.ROOT); }
    public Component title() { return Component.translatable("item.beatjapgun." + getSerializedName()); }
    public Component description() { return Component.translatable("module.beatjapgun." + getSerializedName()); }
}
