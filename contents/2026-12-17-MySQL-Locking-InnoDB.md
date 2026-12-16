
# Introduction 

- InnoDB는 몇가지 Locking Concepts을 가지고 있다. 
- 이들의 사용법이나 동작 방식은 **Transaction Isolation Level** 에 따라 크게 달라진다. 

> …동시에 여러 트랜잭션이 데이터를 변경하고 조회할 때, 격리 수준은 성능과 신뢰성, 일관성, 결과 재현성 사이의 균형을 미세하게 조정하는 설정입니다.[~ 14.7.2.1 Transaction Isolation Levels](https://dev.mysql.com/doc/refman/9.7/en/innodb-transaction-isolation-levels.html)


- InnoDB에는 4개의 격리 수준이 있다. (가장 엄격한 수준부터 덜 엄격한 순서까지)
  - SERIALIZABLE
  - REPEATABLE READ (default)
  - READ COMMITTED
  - READ UNCOMMITTED

- 잠금(Locking)은 격리 수준에 동작이 매우 달라진다.

# InnoDB Lock Types

- InnoDB의 Lock은 둘 중 하나다.
  - **shared** 
    - (A shared (S) lock permits the transaction that holds the lock to read a row.)
  - **exclusive** 
    - (An exclusive (X) lock permits the transaction that holds the lock to update or delete a row.)
    - exclusive lock은 UPDATE, DELETE, INSERT 같은 쓰기 작업하면 자동으로 걸린다.

![innoDB-lock-type.png](asset/innoDB-lock-type.png)


- 잠금을 통해서 InnoDB는 데이터를 보호하여 결과 재현성을 보장한다.

![innoDB-lock-index.png](asset/innoDB-lock-index.png)



### Lock Range 

#### Next-Key Locks

- Record Locks과 Record Locks의 결합 형태

#### Record Locks

- 인덱스 내의 특정 행에 설정되는 잠금.
- 하나의 행 index 20에 잠금을 거는 것.
- 10, 30은 별도 충돌 없으면 계속 작업을 할 수 있다.

![record-lock.png](asset/record-lock.png)

```
-- LOCK_TYPE: SHARED_READ
-- open transaction
BEGIN;
-- perform read
SELECT *
FROM `books`
-- obtain a shared (S) lock
WHERE `id` = 20 FOR SHARE; 
--

-- LOCK_TYPE: SHARED_WRITE
-- open transaction
BEGIN;
-- perform read
SELECT *
FROM `books`
-- obtain an exclusive (X) lock
WHERE `id` = 20 FOR UPDATE;
```



#### Gap Locks

- Gap Locks은 인덱스 내의 특정 값 범위에 걸리는 잠금
- 해당 갭에 속하는 레코드를 INSERT , UPDATE 또는 DELETE 할 수 없다.
- Gap Locks은 모든 인덱스에 설정될 수 있다.

```
인덱스 값:     10              20              30
               ●---------------●---------------●
                   잠긴 갭
                 (10, 20)

다른 트랜잭션: INSERT 값 15  ── 대기
```

# Transaction Isolation Level

- 위 Lock 개념이 어떻게 사용되는지 살펴본다.

### SERIALIZABLE

- 쿼리로 읽는 모든 인덱스 record에 lock이 걸린다. - [14.7.3 Locks Set by Different SQL Statements in InnoDB](https://dev.mysql.com/doc/refman/5.7/en/innodb-locks-set.html)

### REPEATABLE READ

- REPEATABLE READ 를 사용하는 트랜잭션은 트랜잭션의 첫 번째 읽기 시점과 동일한 시점(“스냅샷”)에서 읽기가 수행되는 것처럼 동작
- 후속 읽기 작업에서 나타나거나 사라지는 팬텀 행 읽기를 방지

![repeatable-read-snapshot.png](asset/repeatable-read-snapshot.png)

- 단, InnoDB가 UPDATE 또는 DELETE 에 대한 행을 선택할 때는 스냅샷된 레코드를 사용할 수 없다.

![repeatable-read-write.png](asset/repeatable-read-write.png)

- unique index로 SELECT하면 record lock을 사용한다. 
- non-unique index에는 InnoDB는 두 개의 잠금을 획득한다.
  - clustered index에 record locks
  - 보조 인덱스의 next-key lock

#### READ COMMITTED

- 일반 SELECT는 실행할 때마다 새로운 스냅샷을 읽는다.
  - 같은 트랜잭션에서 같은 쿼리를 다시 실행해도, 그 사이 다른 트랜잭션이 커밋한 변경이 보일 수 있다. 
  - 따라서 REPEATABLE READ와 달리 트랜잭션 내에서 같은 결과가 유지된다고 보장하지 않는다.

![read-commited.png](asset/read-commited.png)


### 결론 

- REPEATABLE READ: 비고유 인덱스나 범위 검색이면 레코드와 갭을 함께 잠그는 넥스트키 잠금이 걸릴 수 있다.
- READ COMMITTED: 일반적으로 갭은 잠그지 않고, 찾은 인덱스 레코드에 S 잠금을 겁니다. 그래서 같은 갭에 INSERT가 가능해질 수 있다.

#### 쇼피파이 예시

- Overselling 보호를 위한 조치
  - 결제가 시작되면 재고에 예약 상태 부여
  - 결제가 성공하면 재고 원장 차감

- 재고를 수량 증차감이 아닌 판매가능 행으로 관리 (row 하나가 재고 1개)
- MySQL Skip Lock으로 예약 재고 확인
- REPEATABLE READ, READ COMMITTED로 변경해 gap lock 해소하여 성능 극대화

![shofify-sales-example.png](asset/shofify-sales-example.png)

--- 

출처 
- https://jahfer.com/posts/innodb-locks/
- https://shopify.engineering/scaling-inventory-reservations
