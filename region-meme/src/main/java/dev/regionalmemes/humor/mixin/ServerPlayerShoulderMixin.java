package dev.regionalmemes.humor.mixin;

import dev.regionalmemes.humor.GuangdongPets;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Invoker;

@Mixin(ServerPlayer.class)
abstract class ServerPlayerShoulderMixin implements GuangdongPets.ShoulderAccess {
    @Override @Invoker("setShoulderEntityLeft")
    public abstract void regionalMemes$left(CompoundTag data);

    @Override @Invoker("setShoulderEntityRight")
    public abstract void regionalMemes$right(CompoundTag data);
}
