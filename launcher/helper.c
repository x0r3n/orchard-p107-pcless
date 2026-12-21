/* SPDX-License-Identifier: GPL-2.0-only */
/* Copyright (where applicable) 2026 x0r3n */
#include <CommonCrypto/CommonDigest.h>
#include <sys/stat.h>
#include <sys/sysctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>

#define BOOTDIR "/private/var/root/orchard-pcless"
#define KLOADER BOOTDIR "/kloader"
#define NORMAL BOOTDIR "/iBEC.p107.pcless.raw"
#define DIAG BOOTDIR "/iBEC.p107.stop-kernelcache.raw"
#include "hashes.h"

/* Fixed paths only; no shell, downloaded input or caller-selected filenames. */
static int trusted_dir(const char *p) {
    struct stat s;
    return !lstat(p,&s) && S_ISDIR(s.st_mode) && s.st_uid == 0 && !(s.st_mode & 022);
}
static int check_file(const char *p, const char *want) {
    struct stat s;
    unsigned char buf[16384], digest[CC_SHA256_DIGEST_LENGTH];
    char hex[65];
    CC_SHA256_CTX c;
    ssize_t n;
    int fd = open(p,O_RDONLY|O_NOFOLLOW|O_NONBLOCK);
    if (fd < 0) return 0;
    if (fstat(fd,&s) || !S_ISREG(s.st_mode) || s.st_uid != 0 || (s.st_mode & 022)) {
        close(fd); return 0;
    }
    CC_SHA256_Init(&c);
    while ((n=read(fd,buf,sizeof(buf)))>0) CC_SHA256_Update(&c,buf,(CC_LONG)n);
    close(fd);
    if (n<0) return 0;
    CC_SHA256_Final(digest,&c);
    for (unsigned i=0;i<sizeof(digest);i++) snprintf(hex+2*i,3,"%02x",digest[i]);
    return !strcmp(hex,want);
}
static int sys_is(const char *key,const char *expected) {
    char value[64]={0}; size_t n=sizeof(value);
    return !sysctlbyname(key,value,&n,0,0) && n>0 && n<=sizeof(value) && value[n-1]==0 && !strcmp(value,expected);
}
static int part(const char *p) {
    struct stat s;
    return !stat(p,&s) && S_ISBLK(s.st_mode);
}
int main(int argc,char **argv) {
    int mode;
    if (argc!=2) return 2;
    if (!strcmp(argv[1],"check")) mode=0;
    else if (!strcmp(argv[1],"boot")) mode=1;
    else if (!strcmp(argv[1],"diagnostic")) mode=2;
    else return 2;
    if (getuid()!=0 && getuid()!=501) return 10;
    if (setgid(0) || setuid(0) || getuid()!=0) return 10;
    if (!sys_is("hw.machine","iPad2,7") || !sys_is("kern.osversion",EXPECTED_BUILD)) return 11;
    if (!trusted_dir("/") || !trusted_dir("/private") || !trusted_dir("/private/var") ||
        !trusted_dir("/private/var/root") || !trusted_dir(BOOTDIR)) return 12;
    if (!part("/dev/disk0s1s3") || !part("/dev/disk0s1s4")) return 13;
    if (!check_file(KLOADER,HASH_KLOADER) || !check_file(NORMAL,HASH_NORMAL) ||
        !check_file("/devicetree",HASH_DT) || !check_file("/ramdisk",HASH_RD) ||
        !check_file("/kernelcache",HASH_KC)) return 14;
    if (!mode) return 0;
    if (mode==2 && !check_file(DIAG,HASH_DIAG)) return 15;
    if (chdir(BOOTDIR)) return 12;
    sync(); sync();
    char *args[]={ (char *)KLOADER, (char *)(mode==2 ? DIAG : NORMAL), 0 };
    char *env[]={ "PATH=/usr/bin:/bin:/usr/sbin:/sbin", "HOME=/var/root", "USER=root", "LOGNAME=root", 0 };
    execve(KLOADER,args,env);
    return 16;
}
