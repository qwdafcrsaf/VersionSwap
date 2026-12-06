package versionswap.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import versionswap.nbt.tag.CompoundTag;
import versionswap.nbt.tag.ListTag;
import versionswap.nbt.tag.StringTag;
import versionswap.nbt.tag.Tag;
import versionswap.protocol.api.connection.UserConnection;
import versionswap.protocol.api.minecraft.RegistryEntry;
import versionswap.protocol.util.TagUtil;

/**
 * 26.3 有两处注册表格式变化，26.1 解析不了，原样透传会导致 Registry Loading 失败：
 *
 * 1) biome 的 minecraft:visual/ambient_particles 从 ListTag 变成
 *    {argument: [...], modifier: "append"|"replace"}
 * 2) trim_material 从 {description, palette_id:"minecraft:trim/amethyst"}
 *    变成 26.1 的 {description, asset_name:"amethyst"}
 *    这一步协议层自己会做（读 palette_id 写 asset_name），这里只做兜底：
 *    万一某条目没有 palette_id 就补一个，避免那边空指针把整包废掉。
 */
@Mixin(targets = "versionswap.backwards.api.rewriters.BackwardsRegistryRewriter")
public class MixinBackwardsRegistryRewriter {

    @Inject(method = "updateAttributes", at = @At("TAIL"), require = 0)
    private void versionswap$unwrapAmbientParticles(CompoundTag attributes, CallbackInfo ci) {
        try {
            String key = TagUtil.getNamespacedTagKey(attributes, "visual/ambient_particles");
            if (key == null) {
                return;
            }
            Tag value = attributes.get(key);
            if (!(value instanceof CompoundTag)) {
                return;
            }
            CompoundTag wrapper = (CompoundTag) value;
            if (!wrapper.contains("argument")) {
                return;
            }
            Tag argument = wrapper.get("argument");
            if (argument instanceof ListTag) {
                attributes.put(key, argument);
            }
        } catch (Throwable ignored) {
        }
    }

    @Inject(method = "handle", at = @At("HEAD"), require = 0)
    private void versionswap$fixTrimMaterial(UserConnection user, String registryKey,
                                             RegistryEntry[] entries,
                                             CallbackInfoReturnable<RegistryEntry[]> cir) {
        try {
            if (registryKey == null || !registryKey.endsWith("trim_material")) {
                return;
            }
            for (RegistryEntry entry : entries) {
                if (entry == null) {
                    continue;
                }
                Tag tag = entry.tag();
                if (!(tag instanceof CompoundTag)) {
                    continue;
                }
                CompoundTag compound = (CompoundTag) tag;
                // 有 palette_id 就原样留着，交给协议层自己的转换逻辑处理（它会读 palette_id 写 asset_name）。
                // 这里只在 palette_id 缺失时才补一个，避免那边读空指针。
                if (compound.contains("palette_id")) {
                    continue;
                }
                Tag assetTag = compound.get("asset_name");
                if (!(assetTag instanceof StringTag)) {
                    continue;
                }
                String assetName = ((StringTag) assetTag).getValue();
                if (assetName.isEmpty()) {
                    continue;
                }
                compound.putString("palette_id", "minecraft:trim/" + assetName);
            }
        } catch (Throwable ignored) {
        }
    }
}
